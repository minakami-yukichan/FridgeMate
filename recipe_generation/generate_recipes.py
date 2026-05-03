#!/usr/bin/env python3
"""
Batch-generate seed recipes JSON via OpenAI, matching backend/app/seed_data/load.py.
Loads API keys from repository backend/.env by default.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field, field_validator

DifficultyLevel = Literal["简单", "中等", "困难"]

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
DEFAULT_ENV_PATH = REPO_ROOT / "backend" / ".env"
DEFAULT_OUT = HERE / "out" / "recipes_generated.json"


class SeedIngredient(BaseModel):
    name: str = Field(max_length=64)
    quantity: float = Field(gt=0)
    unit: str = Field(max_length=16)


class SeedStep(BaseModel):
    step: int = Field(ge=1)
    description: str = Field(min_length=1, max_length=8000)


class SeedRecipe(BaseModel):
    recipe_name: str = Field(max_length=64)
    cuisine_type: str = Field(max_length=16)
    flavor_type: str = Field(max_length=16)
    image_url: str | None = None
    cooking_time: int = Field(ge=1, le=600)
    difficulty_level: DifficultyLevel
    scene_tags: list[str] = Field(default_factory=list)
    default_servings: int = Field(default=2, ge=1, le=20)
    ingredient_list: list[SeedIngredient] = Field(min_length=1, max_length=40)
    cooking_steps: list[SeedStep] = Field(min_length=1, max_length=30)
    nutrition_info: dict[str, Any] | None = None

    @field_validator("scene_tags")
    @classmethod
    def scene_tags_reasonable(cls, v: list[str]) -> list[str]:
        out: list[str] = []
        for t in v[:12]:
            s = str(t).strip()
            if s and len(s) <= 16:
                out.append(s)
        return out

    def to_seed_dict(self) -> dict[str, Any]:
        """Dump shape compatible with load_seed_data JSON items."""
        d = self.model_dump(exclude_none=True)
        if self.image_url is None and "image_url" not in d:
            d["image_url"] = None
        return d


def load_env(env_path: Path) -> None:
    if env_path.is_file():
        load_dotenv(env_path, override=False)
    else:
        print(f"Warning: env file not found: {env_path}, using process environment only.", file=sys.stderr)


class ModelJsonError(Exception):
    """Raised when the model response is not valid JSON."""

    def __init__(self, raw: str, inner: Exception):
        self.raw = raw
        super().__init__(str(inner))


def get_client() -> OpenAI:
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key:
        sys.exit("OPENAI_API_KEY is not set. Configure backend/.env or export the variable.")
    base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
    return OpenAI(api_key=key, base_url=base)


def chat_json(
    client: OpenAI, model: str, temperature: float, system: str, user: str
) -> tuple[dict[str, Any], str]:
    resp = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},
    )
    content = resp.choices[0].message.content or "{}"
    try:
        return json.loads(content), content
    except json.JSONDecodeError as e:
        raise ModelJsonError(content, e) from e


def generate_dish_names(client: OpenAI, model: str, temperature: float, count: int) -> list[str]:
    system = "你只输出合法 JSON 对象，不要 Markdown，不要解释。"
    user = f"""请生成恰好 {count} 个不同的中式家常菜菜名，覆盖不同菜系与做法（炒、蒸、汤、凉菜等），不要与彼此重复。
输出 JSON 格式：{{"dish_names": ["菜名1", "菜名2", ...]}}
每个菜名不超过 20 个汉字，共 {count} 个字符串。"""
    data, _raw = chat_json(client, model, temperature, system, user)
    names = data.get("dish_names") or data.get("names")
    if not isinstance(names, list):
        raise ValueError("Expected dish_names array in JSON")
    cleaned: list[str] = []
    for n in names:
        s = str(n).strip()
        if s and s not in cleaned:
            cleaned.append(s)
    if len(cleaned) < count:
        raise ValueError(f"Expected at least {count} unique dish names, got {len(cleaned)}")
    return cleaned[:count]


def read_name_file(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    names: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            names.append(s)
    return names


def normalize_cooking_steps(steps: Any) -> list[dict[str, Any]]:
    """Fix common LLM mistakes, e.g. {\"2\": 2, \"description\": \"...\"} instead of {\"step\": 2, ...}."""
    if not isinstance(steps, list):
        raise ValueError("cooking_steps must be a list")
    out: list[dict[str, Any]] = []
    for idx, raw in enumerate(steps):
        if not isinstance(raw, dict):
            raise ValueError(f"cooking_steps[{idx}] must be an object")
        d = dict(raw)
        desc = d.get("description") or d.get("desc")
        if desc is None or not str(desc).strip():
            raise ValueError(f"cooking_steps[{idx}] missing non-empty description")
        desc = str(desc).strip()
        step_val = d.get("step")
        if isinstance(step_val, str) and step_val.strip().isdigit():
            step_val = int(step_val.strip())
        if step_val is None:
            for k, _v in d.items():
                if k in ("description", "desc"):
                    continue
                if isinstance(k, str) and k.isdigit():
                    step_val = int(k)
                    break
        if step_val is None:
            step_val = idx + 1
        out.append({"step": int(step_val), "description": desc})
    return out


def normalize_recipe_item(item: dict[str, Any]) -> dict[str, Any]:
    """Return a shallow copy with cooking_steps normalized for Pydantic."""
    fixed = dict(item)
    if "cooking_steps" in fixed:
        fixed["cooking_steps"] = normalize_cooking_steps(fixed["cooking_steps"])
    return fixed


BATCH_SYSTEM = """你是中餐菜谱结构化数据助手。只输出合法 JSON，不要 Markdown，不要解释。
必须输出一个 JSON 对象，且仅含键 "recipes"，值为数组。数组长度必须等于用户要求的本批菜数量。
每个元素必须严格包含这些键：
recipe_name, cuisine_type, flavor_type, cooking_time, difficulty_level,
ingredient_list, cooking_steps
可选键：image_url（null）、scene_tags（字符串数组）、default_servings（整数）、nutrition_info（对象）

约束（违反则数据无法入库）：
- recipe_name：最多 20 个汉字以内，不要标点堆砌。
- cuisine_type、flavor_type：各最多 6 个汉字，常见取值如 家常菜、川菜、粤菜、清淡、微辣、酸辣。
- difficulty_level 只能是：简单、中等、困难
- cooking_time：整数，分钟，1～120 之间较合理。
- ingredient_list：至少 3 项；每项 name（食材名）、quantity（正数）、unit（单位，如 克、个、毫升、瓣、根），unit 最多 4 个汉字。
- cooking_steps：至少 3 步；每一步必须是对象，且只能使用这两个英文键名：\"step\"（整数，从 1 递增）与 \"description\"（字符串）。严禁用 \"1\"、\"2\"、\"3\" 等数字字符串作为键名代替 step。
- 食材用量应可称量，避免「适量」作为 quantity；盐糖可用具体克数。
"""


def generate_recipe_batch(
    client: OpenAI,
    model: str,
    temperature: float,
    dish_names: list[str],
    raw_out: list[str],
) -> list[dict[str, Any]]:
    """Parse model output; on success returns recipes. Always sets raw_out[0] to last model text after a successful HTTP parse."""
    n = len(dish_names)
    lines = "\n".join(f"{i+1}. {name}" for i, name in enumerate(dish_names))
    user = f"""请为下列 {n} 道菜各生成一条完整菜谱数据（顺序与列表一致）：

{lines}

输出：{{"recipes": [ ... 恰好 {n} 个对象 ... ]}}
每个对象的 recipe_name 必须与上面对应行的菜名一致（可去掉序号前缀）。"""
    try:
        data, raw = chat_json(client, model, temperature, BATCH_SYSTEM, user)
    except ModelJsonError as e:
        raw_out.clear()
        raw_out.append(e.raw)
        raise
    raw_out.clear()
    raw_out.append(raw)
    recipes = data.get("recipes")
    if not isinstance(recipes, list):
        raise ValueError('Expected top-level key "recipes" with array value')
    if len(recipes) != n:
        raise ValueError(f"Expected {n} recipes in batch, got {len(recipes)}")
    validated: list[dict[str, Any]] = []
    for item in recipes:
        if not isinstance(item, dict):
            raise ValueError("Each recipe must be an object")
        try:
            normalized = normalize_recipe_item(item)
        except ValueError as e:
            name = item.get("recipe_name", "?")
            raise ValueError(f"Recipe {name!r}: {e}") from e
        model_obj = SeedRecipe.model_validate(normalized)
        validated.append(model_obj.to_seed_dict())
    return validated


def chunked(seq: list[str], size: int) -> list[list[str]]:
    return [seq[i : i + size] for i in range(0, len(seq), size)]


def write_failed(out_dir: Path, batch_idx: int, raw_text: str | None, err: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"failed_batch_{batch_idx}.json"
    payload = {"batch_index": batch_idx, "error": err, "raw_model_text": raw_text}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate seed-format recipes via OpenAI.")
    parser.add_argument(
        "--env",
        type=Path,
        default=DEFAULT_ENV_PATH,
        help="Path to .env (default: ../backend/.env from repo root)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help="Output JSON path",
    )
    parser.add_argument("--names", type=Path, default=None, help="Text file: one dish name per line (mode A)")
    parser.add_argument(
        "--auto-names",
        action="store_true",
        help="Explicitly use mode B (same as omitting --names). Ignored if --names is set.",
    )
    parser.add_argument("--count", type=int, default=50, help="Total number of recipes (default 50)")
    parser.add_argument("--batch-size", type=int, default=10, help="Recipes per API call")
    parser.add_argument("--temperature", type=float, default=0.4)
    args = parser.parse_args()

    count = args.count
    if count < 1:
        sys.exit("--count must be >= 1")
    batch_size = args.batch_size
    if batch_size < 1:
        sys.exit("--batch-size must be >= 1")

    load_env(args.env.resolve())
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
    client = get_client()

    if args.names:
        names = read_name_file(args.names.resolve())
        if len(names) < count:
            sys.exit(f"Need at least {count} non-empty lines in {args.names}, got {len(names)}")
        names = names[:count]
    else:
        # Mode B: no name file — model generates dish names first
        print(f"Generating {count} dish names via model...", file=sys.stderr)
        names = generate_dish_names(client, model, args.temperature, count)

    out_path = args.out.resolve()
    out_dir = out_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    all_recipes: list[dict[str, Any]] = []
    seen: set[str] = set()

    batches = chunked(names, batch_size)
    for idx, batch in enumerate(batches):
        print(f"Batch {idx + 1}/{len(batches)} ({len(batch)} dishes)...", file=sys.stderr)
        raw_box: list[str] = []
        try:
            batch_data = generate_recipe_batch(client, model, args.temperature, batch, raw_box)
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
            raw_text = raw_box[0] if raw_box else None
            fp = write_failed(out_dir, idx, raw_text, err)
            print(f"Batch {idx} failed: {err}. Wrote {fp}", file=sys.stderr)
            sys.exit(1)

        for r in batch_data:
            key = r.get("recipe_name", "").strip()
            if key in seen:
                continue
            seen.add(key)
            all_recipes.append(r)

    if len(all_recipes) < count:
        print(
            f"Warning: only {len(all_recipes)} unique recipes after merge (expected {count}).",
            file=sys.stderr,
        )

    out_path.write_text(json.dumps(all_recipes, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(all_recipes)} recipes to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
