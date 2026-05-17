from itertools import combinations
from uuid import uuid4
import logging

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.llm import extract_requirements, generate_chat_reply
from app.recommend import recommend_by_inventory
from app.response import success, BizException
from app.schemas import ByInventoryData, ByInventoryRequest, DialogueData, DialogueRequest
from app.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/recommend", tags=["推荐"])
_SESSIONS: dict[str, dict] = {}


@router.post("/by-inventory")
def by_inventory(
    payload: ByInventoryRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = payload or ByInventoryRequest()
    recommendations, expiring_alerts = recommend_by_inventory(
        db,
        current_user,
        limit=req.limit,
        only_in_stock=req.only_in_stock,
    )
    data = ByInventoryData(recommendations=recommendations, expiring_alerts=expiring_alerts)
    return success(data.model_dump())


@router.post("/meal-combo")
def meal_combo(
    payload: dict | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payload = payload or {}
    limit = 5
    recommendations, _ = recommend_by_inventory(
        db, current_user, limit=max(6, limit * 2), only_in_stock=False
    )
    combos = []
    for a, b in combinations(recommendations[:6], 2):
        combo_missing = a.missing_ingredients + b.missing_ingredients
        combos.append(
            {
                "combo_id": str(uuid4()),
                "combo_name": f"{a.recipe_name} + {b.recipe_name}",
                "recipes": [a.model_dump(), b.model_dump()],
                "total_time": a.cooking_time + b.cooking_time,
                "missing_ingredients": [m.model_dump() for m in combo_missing],
                "_score": getattr(a, "_score", 0.0) + getattr(b, "_score", 0.0),
            }
        )
    combos.sort(key=lambda x: x["_score"], reverse=True)
    for combo in combos:
        combo.pop("_score", None)

    page = 1
    page_size = limit
    data = {
        "list": combos[:limit],
        "total": len(combos),
        "page": page,
        "page_size": page_size,
        "has_more": len(combos) > page_size,
    }
    return success(data)


@router.post("/by-dialogue")
def by_dialogue(
    payload: DialogueRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        session_id = payload.session_id or f"sess_{uuid4().hex[:12]}"
        session_state = _SESSIONS.get(
            session_id,
            {
                "user_id": current_user.user_id,
                "collected": {
                    "cuisine": None,
                    "flavor": None,
                    "servings": None,
                    "max_time": None,
                    "diet_goal": None,
                    "scene_tags": [],
                },
            },
        )

        merged = extract_requirements(payload.message, session_state["collected"])
        session_state["collected"] = {
            "cuisine": merged.get("cuisine"),
            "flavor": merged.get("flavor"),
            "servings": merged.get("servings"),
            "max_time": merged.get("max_time"),
            "diet_goal": merged.get("diet_goal"),
            "scene_tags": merged.get("scene_tags") or [],
        }
        _SESSIONS[session_id] = session_state

        filled_count = sum(
            1
            for key in ("cuisine", "flavor", "servings", "max_time", "diet_goal")
            if session_state["collected"].get(key)
        )
        if filled_count < 2:
            system_reply = generate_chat_reply(
                collected=session_state["collected"],
                stage="clarifying",
                recommendations_count=0,
            )
            data = DialogueData(
                session_id=session_id,
                stage="clarifying",
                system_reply=system_reply,
                suggested_questions=[
                    "你偏好什么菜系？",
                    "几个人吃？",
                    "希望多久做完？",
                    "喜欢清淡还是偏辣？",
                ],
                collected_requirements=session_state["collected"],
                recommendations=None,
            )
            return success(data.model_dump())

        recommendations, _ = recommend_by_inventory(db, current_user, limit=5, only_in_stock=False)
        system_reply = generate_chat_reply(
            collected=session_state["collected"],
            stage="result",
            recommendations_count=len(recommendations),
        )
        data = DialogueData(
            session_id=session_id,
            stage="result",
            system_reply=system_reply,
            suggested_questions=[],
            collected_requirements=session_state["collected"],
            recommendations=recommendations,
        )
        return success(data.model_dump())
    except BizException:
        raise
    except Exception as exc:
        logger.error(f"by_dialogue error: {exc}")
        raise BizException(5000, "对话服务暂时不可用，请稍后重试") from exc
