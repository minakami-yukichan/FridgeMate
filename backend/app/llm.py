import json
import re
import logging
import time

from openai import OpenAI

from app.config import settings
from app.response import BizException

logger = logging.getLogger(__name__)


def _client() -> OpenAI:
    if not settings.OPENAI_API_KEY:
        raise BizException(5000, "LLM service unavailable")
    return OpenAI(
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL,
        timeout=60.0  # 60s timeout for Deep Seek API
    )


def extract_requirements(user_text: str, collected: dict) -> dict:
    prompt = f"""
你是中文厨房助手，需要从用户消息中提取烹饪需求，合并进已收集槽位，输出 JSON。
已收集槽位: {json.dumps(collected, ensure_ascii=False)}
用户最新消息: {user_text}

提取规则：
- cuisine: 菜系，包括川菜、粤菜、浙菜、湘菜、素菜等
- flavor: 口味偏好，包括清淡、辣、甜等
- servings: 用餐人数，从"1人"、"2人"、"3人"、"4人+"等识别出数字
- max_time: 烹饪时间限制（分钟），从"15分钟"、"30分钟"、"1小时"等识别
- diet_goal: 饮食目标，如减脂、健身、低卡、素食等
- scene_tags: 场景标签数组，如快手菜、家常菜、宴客、聚餐等

输出字段：
- cuisine: string|null - 菜系名称
- flavor: string|null - 口味名称
- servings: int|null - 人数
- max_time: int|null - 时间（分钟）
- diet_goal: string|null - 饮食目标
- scene_tags: string[] - 场景标签列表

只输出 JSON，不要解释。
"""
    max_retries = 3
    print(f"[LLM] Starting extract_requirements with input: {user_text[:50]}")  # DEBUG
    for attempt in range(max_retries):
        try:
            print(f"[LLM] extract_requirements attempt {attempt + 1}/{max_retries}")  # DEBUG
            logger.info(f"extract_requirements attempt {attempt + 1}/{max_retries}")
            start_time = time.time()

            client = _client()
            resp = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                temperature=0,
                messages=[
                    {"role": "system", "content": "你只输出 JSON。"},
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
            )
            elapsed = time.time() - start_time
            print(f"[LLM] extract_requirements succeeded in {elapsed:.2f}s")  # DEBUG
            logger.info(f"extract_requirements succeeded in {elapsed:.2f}s")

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
            elapsed = time.time() - start_time if 'start_time' in locals() else 0
            print(f"[LLM] extract_requirements attempt {attempt + 1} FAILED after {elapsed:.2f}s: {type(exc).__name__}: {str(exc)[:100]}")  # DEBUG
            logger.warning(f"extract_requirements attempt {attempt + 1} failed after {elapsed:.2f}s: {type(exc).__name__}: {exc}")

            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # 2s, 4s for retries
                logger.info(f"Retrying in {wait_time}s...")
                time.sleep(wait_time)
                continue

            logger.error(f"extract_requirements failed after {max_retries} attempts")
            # Return collected as-is when LLM fails, allowing dialogue to continue
            return collected


def extract_inventory_delta(text: str) -> list[dict]:
    prompt = f"""
解析用户描述的食材库存变更，输出 JSON 数组。
正数表示增加，负数表示扣减。
用户消息: {text}
输出格式:
[{{"ingredient_name":"鸡蛋","delta_quantity":-2,"unit":"个"}}]
只输出 JSON，不要解释。
"""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            logger.info(f"extract_inventory_delta attempt {attempt + 1}/{max_retries}")
            start_time = time.time()

            client = _client()
            resp = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                temperature=0,
                messages=[
                    {"role": "system", "content": "你只输出 JSON 数组，不要包裹在对象里。"},
                    {"role": "user", "content": prompt},
                ],
            )
            elapsed = time.time() - start_time
            logger.info(f"extract_inventory_delta succeeded in {elapsed:.2f}s")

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
            elapsed = time.time() - start_time if 'start_time' in locals() else 0
            logger.warning(f"extract_inventory_delta attempt {attempt + 1} failed after {elapsed:.2f}s: {type(exc).__name__}: {exc}")

            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # 2s, 4s for retries
                logger.info(f"Retrying in {wait_time}s...")
                time.sleep(wait_time)
                continue

            logger.error(f"extract_inventory_delta failed after {max_retries} attempts")
            # Return empty list when LLM fails, allowing operation to continue
            return []


def generate_chat_reply(collected: dict, stage: str, recommendations_count: int) -> str:
    fallback = (
        "我还需要补充一点信息，才能更准确地推荐。"
        if stage == "clarifying"
        else "根据你的需求，我给你推荐这些菜。"
    )
    max_retries = 2
    for attempt in range(max_retries):
        try:
            logger.info(f"generate_chat_reply attempt {attempt + 1}/{max_retries} (stage={stage})")
            start_time = time.time()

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
            elapsed = time.time() - start_time
            logger.info(f"generate_chat_reply succeeded in {elapsed:.2f}s")

            content = (resp.choices[0].message.content or "").strip()
            return content or fallback
        except Exception as exc:
            elapsed = time.time() - start_time if 'start_time' in locals() else 0
            logger.warning(f"generate_chat_reply attempt {attempt + 1} failed after {elapsed:.2f}s: {type(exc).__name__}: {exc}")

            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # 2s for retry
                logger.info(f"Retrying in {wait_time}s...")
                time.sleep(wait_time)
                continue

            logger.error(f"generate_chat_reply failed after {max_retries} attempts, using fallback")
            return fallback
