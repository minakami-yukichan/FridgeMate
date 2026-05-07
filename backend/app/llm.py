import json
import re

from openai import OpenAI

from app.config import settings
from app.response import BizException


def _client() -> OpenAI:
    if not settings.OPENAI_API_KEY:
        raise BizException(5000, "LLM service unavailable")
    return OpenAI(api_key=settings.OPENAI_API_KEY, base_url=settings.OPENAI_BASE_URL)


def extract_requirements(user_text: str, collected: dict) -> dict:
    client = _client()
    prompt = f"""
你是中文厨房助手，需要把用户最新消息合并进已收集槽位，输出 JSON。
已收集槽位: {json.dumps(collected, ensure_ascii=False)}
用户最新消息: {user_text}
输出字段：
- cuisine: string|null
- flavor: string|null
- servings: int|null
- max_time: int|null
- diet_goal: string|null
- scene_tags: string[]
只输出 JSON，不要解释。
"""
    try:
        resp = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            temperature=0,
            messages=[
                {"role": "system", "content": "你只输出 JSON。"},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
        )
        content = resp.choices[0].message.content or "{}"
        parsed = json.loads(content)
        return {
            "cuisine": parsed.get("cuisine"),
            "flavor": parsed.get("flavor"),
            "servings": parsed.get("servings"),
            "max_time": parsed.get("max_time"),
            "diet_goal": parsed.get("diet_goal"),
            "scene_tags": parsed.get("scene_tags") or [],
        }
    except BizException:
        raise
    except Exception as exc:
        raise BizException(5000, "LLM service unavailable") from exc


def extract_inventory_delta(text: str) -> list[dict]:
    client = _client()
    prompt = f"""
解析用户描述的食材库存变更，输出 JSON 数组。
正数表示增加，负数表示扣减。
用户消息: {text}
输出格式:
[{{"ingredient_name":"鸡蛋","delta_quantity":-2,"unit":"个"}}]
只输出 JSON，不要解释。
"""
    try:
        resp = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            temperature=0,
            messages=[
                {"role": "system", "content": "你只输出 JSON 数组，不要包裹在对象里。"},
                {"role": "user", "content": prompt},
            ],
        )
        content = resp.choices[0].message.content or "[]"
        arr_match = re.search(r"\[[\s\S]*\]", content)
        candidate = arr_match.group(0) if arr_match else content
        parsed = json.loads(candidate)
        updates = parsed if isinstance(parsed, list) else []
        result = []
        for item in updates:
            name = item.get("ingredient_name")
            unit = item.get("unit")
            delta = item.get("delta_quantity")
            if not name or not unit or delta is None:
                continue
            result.append(
                {
                    "ingredient_name": str(name),
                    "delta_quantity": float(delta),
                    "unit": str(unit),
                }
            )
        return result
    except BizException:
        raise
    except Exception as exc:
        raise BizException(5000, "LLM service unavailable") from exc


def generate_chat_reply(collected: dict, stage: str, recommendations_count: int) -> str:
    fallback = (
        "我还需要补充一点信息，才能更准确地推荐。"
        if stage == "clarifying"
        else "根据你的需求，我给你推荐这些菜。"
    )
    try:
        client = _client()
        prompt = f"""
你是中文厨房助手。请根据当前会话状态，生成一句自然友好的回复。
当前阶段: {stage}
已收集信息: {json.dumps(collected, ensure_ascii=False)}
推荐数量: {recommendations_count}

要求：
1) clarifying 阶段：根据缺失信息追问用户，语气简洁口语化。
2) result 阶段：自然总结偏好并引出推荐结果，可简要说明推荐依据。
3) 仅输出一句中文纯文本，不要 JSON、不要前后缀说明。
"""
        resp = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            temperature=0.7,
            messages=[
                {"role": "system", "content": "你是友好的中文厨房助手，只输出纯文本。"},
                {"role": "user", "content": prompt},
            ],
        )
        content = (resp.choices[0].message.content or "").strip()
        return content or fallback
    except Exception:
        return fallback
