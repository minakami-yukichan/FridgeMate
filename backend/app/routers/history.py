from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import CookingHistory, Inventory, Recipe, RecipeIngredient, User
from app.response import BizException, success
from app.schemas import HistoryAddRequest, HistoryCreateData, HistoryRecord, PaginatedHistoryData

router = APIRouter(prefix="/api/history", tags=["历史"])


@router.get("/list")
def list_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    base = select(CookingHistory).where(CookingHistory.user_id == current_user.user_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.order_by(CookingHistory.cooked_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    recipe_ids = [r.recipe_id for r in rows]
    recipe_map = {
        r.recipe_id: r
        for r in db.scalars(select(Recipe).where(Recipe.recipe_id.in_(recipe_ids))).all()
    } if recipe_ids else {}

    records: list[HistoryRecord] = []
    for row in rows:
        recipe = recipe_map.get(row.recipe_id)
        if not recipe:
            continue
        records.append(
            HistoryRecord(
                history_id=row.history_id,
                recipe_id=recipe.recipe_id,
                recipe_name=recipe.recipe_name,
                image_url=recipe.image_url,
                cooking_time=recipe.cooking_time,
                difficulty_level=recipe.difficulty_level,
                feedback_score=row.feedback_score,
                cooked_at=row.cooked_at.isoformat(),
            )
        )

    data = PaginatedHistoryData(
        list=records,
        total=total,
        page=page,
        page_size=page_size,
        has_more=page * page_size < total,
    )
    return success(data.model_dump())


@router.post("/add")
def add_history(
    payload: HistoryAddRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    recipe = db.scalar(select(Recipe).where(Recipe.recipe_id == payload.recipe_id))
    if recipe is None:
        raise BizException(4040, "not found")

    ingredients = db.scalars(
        select(RecipeIngredient).where(RecipeIngredient.recipe_id == payload.recipe_id)
    ).all()
    inventory_rows = db.scalars(
        select(Inventory).where(Inventory.user_id == current_user.user_id)
    ).all()
    inv_by_id = {row.inventory_id: row for row in inventory_rows}

    plan: list[tuple[Inventory, float]] = []
    for ing in ingredients:
        target = next(
            (
                row
                for row in inventory_rows
                if row.ingredient_name == ing.name and row.unit == ing.unit
            ),
            None,
        )
        if target is None:
            raise BizException(4000, f"库存不足: {ing.name}")
        plan.append((target, float(ing.quantity)))

    if payload.adjustments:
        adjust_map = {adj.inventory_id: adj.actual_used for adj in payload.adjustments}
        plan = [(inv, adjust_map.get(inv.inventory_id, used)) for inv, used in plan]
        for inv_id in adjust_map:
            if inv_id not in inv_by_id:
                raise BizException(4000, "bad request")

    updates = []
    try:
        for inv, used in plan:
            before = float(inv.quantity)
            if before < used:
                raise BizException(4000, f"库存不足: {inv.ingredient_name}")
        for inv, used in plan:
            before = float(inv.quantity)
            after = round(before - used, 2)
            inv.quantity = after
            updates.append(
                {
                    "inventory_id": inv.inventory_id,
                    "ingredient_name": inv.ingredient_name,
                    "before_quantity": before,
                    "after_quantity": after,
                    "unit": inv.unit,
                }
            )
        history = CookingHistory(
            user_id=current_user.user_id,
            recipe_id=payload.recipe_id,
            feedback_score=payload.feedback_score,
            inventory_updates_json=updates,
        )
        db.add(history)
        db.commit()
        db.refresh(history)
    except Exception:
        db.rollback()
        raise

    return success(
        HistoryCreateData(history_id=history.history_id, inventory_updates=updates).model_dump()
    )
