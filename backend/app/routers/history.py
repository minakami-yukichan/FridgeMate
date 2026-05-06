from collections.abc import Sequence
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import (
    CookingHistory,
    Inventory,
    PrivateRecipe,
    PrivateRecipeIngredient,
    Recipe,
    RecipeIngredient,
    User,
)
from app.response import BizException, success
from app.schemas import (
    HistoryAddRequest,
    HistoryCreateData,
    HistoryNotesUpdateRequest,
    HistoryRecord,
    PaginatedHistoryData,
)

router = APIRouter(prefix="/api/history", tags=["历史"])


def _inv_sort_key(inv: Inventory):
    # 优先消耗快过期/更早购买的批次；无日期的放后面
    expiry = inv.expiry_date
    purchase = inv.purchase_date
    return (
        1 if expiry is None else 0,
        expiry or date.max,
        1 if purchase is None else 0,
        purchase or date.max,
        inv.updated_at,
    )


def _plan_inventory_use(
    ingredients: Sequence,
    inventory_rows: list[Inventory],
) -> list[tuple[Inventory, float]]:
    plan: list[tuple[Inventory, float]] = []
    for ing in ingredients:
        name = ing.name
        unit = ing.unit
        need = float(ing.quantity)
        candidates = [
            row
            for row in inventory_rows
            if row.ingredient_name == name and row.unit == unit and float(row.quantity) > 0
        ]
        candidates.sort(key=_inv_sort_key)

        have = sum(float(r.quantity) for r in candidates)
        if have < need:
            raise BizException(4000, f"库存不足: {name}")

        remaining = need
        for row in candidates:
            if remaining <= 0:
                break
            before = float(row.quantity)
            use = min(before, remaining)
            if use <= 0:
                continue
            plan.append((row, float(use)))
            remaining = round(remaining - use, 10)
    return plan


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

    pub_ids = [r.recipe_id for r in rows if r.recipe_id]
    priv_ids = [r.private_recipe_id for r in rows if r.private_recipe_id]
    recipe_map = {
        r.recipe_id: r
        for r in db.scalars(select(Recipe).where(Recipe.recipe_id.in_(pub_ids))).all()
    } if pub_ids else {}
    private_map = {
        p.private_recipe_id: p
        for p in db.scalars(
            select(PrivateRecipe).where(PrivateRecipe.private_recipe_id.in_(priv_ids))
        ).all()
    } if priv_ids else {}

    records: list[HistoryRecord] = []
    for row in rows:
        if row.recipe_id:
            recipe = recipe_map.get(row.recipe_id)
            if not recipe:
                continue
            records.append(
                HistoryRecord(
                    history_id=row.history_id,
                    source="public",
                    recipe_id=recipe.recipe_id,
                    private_recipe_id=None,
                    recipe_name=recipe.recipe_name,
                    image_url=recipe.image_url,
                    cooking_time=recipe.cooking_time,
                    difficulty_level=recipe.difficulty_level,
                    feedback_score=row.feedback_score,
                    cooking_notes=row.cooking_notes,
                    cooked_at=row.cooked_at.isoformat(),
                )
            )
        elif row.private_recipe_id:
            pr = private_map.get(row.private_recipe_id)
            if not pr:
                continue
            records.append(
                HistoryRecord(
                    history_id=row.history_id,
                    source="private",
                    recipe_id=None,
                    private_recipe_id=pr.private_recipe_id,
                    recipe_name=pr.recipe_name,
                    image_url=None,
                    cooking_time=int(pr.cooking_time or 0),
                    difficulty_level=pr.difficulty_level or "简单",
                    feedback_score=row.feedback_score,
                    cooking_notes=row.cooking_notes,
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
    if payload.recipe_id:
        recipe = db.scalar(select(Recipe).where(Recipe.recipe_id == payload.recipe_id))
        if recipe is None:
            raise BizException(4040, "not found")
        ingredients = db.scalars(
            select(RecipeIngredient).where(RecipeIngredient.recipe_id == payload.recipe_id)
        ).all()
        recipe_id_save = payload.recipe_id
        private_recipe_id_save = None
    else:
        pr = db.scalar(
            select(PrivateRecipe).where(
                PrivateRecipe.private_recipe_id == payload.private_recipe_id,
                PrivateRecipe.user_id == current_user.user_id,
            )
        )
        if pr is None:
            raise BizException(4040, "not found")
        ingredients = db.scalars(
            select(PrivateRecipeIngredient).where(
                PrivateRecipeIngredient.private_recipe_id == pr.private_recipe_id
            )
        ).all()
        recipe_id_save = None
        private_recipe_id_save = pr.private_recipe_id

    inventory_rows = db.scalars(
        select(Inventory).where(Inventory.user_id == current_user.user_id)
    ).all()
    inv_by_id = {row.inventory_id: row for row in inventory_rows}

    try:
        plan = _plan_inventory_use(ingredients, inventory_rows)
    except BizException:
        raise

    if payload.adjustments:
        adjust_map = {adj.inventory_id: adj.actual_used for adj in payload.adjustments}
        for inv_id in adjust_map:
            if inv_id not in inv_by_id:
                raise BizException(4000, "bad request")
        for requested in adjust_map.values():
            if float(requested) < 0:
                raise BizException(4000, "bad request")
        # adjustments 仅允许在本次扣减计划内下调，不允许上调超过原计划值
        plan = [
            (inv, min(float(adjust_map.get(inv.inventory_id, used)), float(used)))
            for inv, used in plan
        ]

    updates = []
    try:
        used_by_id: dict[str, float] = {}
        for inv, used in plan:
            used_by_id[inv.inventory_id] = used_by_id.get(inv.inventory_id, 0.0) + float(used)

        for inv_id, used in used_by_id.items():
            inv = inv_by_id.get(inv_id)
            if inv is None:
                raise BizException(4000, "bad request")
            before = float(inv.quantity)
            if before < used:
                raise BizException(4000, f"库存不足: {inv.ingredient_name}")

        for inv_id, used in used_by_id.items():
            inv = inv_by_id[inv_id]
            before = float(inv.quantity)
            after = round(before - float(used), 2)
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
            recipe_id=recipe_id_save,
            private_recipe_id=private_recipe_id_save,
            feedback_score=payload.feedback_score,
            cooking_notes=payload.cooking_notes,
            inventory_updates_json=updates,
        )
        db.add(history)
        db.commit()
        db.refresh(history)
    except BizException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise

    return success(
        HistoryCreateData(history_id=history.history_id, inventory_updates=updates).model_dump()
    )


def _history_record_from_row(db: Session, row: CookingHistory) -> HistoryRecord:
    if row.recipe_id:
        recipe = db.scalar(select(Recipe).where(Recipe.recipe_id == row.recipe_id))
        if recipe is None:
            raise BizException(4040, "not found")
        return HistoryRecord(
            history_id=row.history_id,
            source="public",
            recipe_id=recipe.recipe_id,
            private_recipe_id=None,
            recipe_name=recipe.recipe_name,
            image_url=recipe.image_url,
            cooking_time=recipe.cooking_time,
            difficulty_level=recipe.difficulty_level,
            feedback_score=row.feedback_score,
            cooking_notes=row.cooking_notes,
            cooked_at=row.cooked_at.isoformat(),
        )
    if row.private_recipe_id:
        pr = db.scalar(select(PrivateRecipe).where(PrivateRecipe.private_recipe_id == row.private_recipe_id))
        if pr is None:
            raise BizException(4040, "not found")
        return HistoryRecord(
            history_id=row.history_id,
            source="private",
            recipe_id=None,
            private_recipe_id=pr.private_recipe_id,
            recipe_name=pr.recipe_name,
            image_url=None,
            cooking_time=int(pr.cooking_time or 0),
            difficulty_level=pr.difficulty_level or "简单",
            feedback_score=row.feedback_score,
            cooking_notes=row.cooking_notes,
            cooked_at=row.cooked_at.isoformat(),
        )
    raise BizException(4040, "not found")


@router.put("/{history_id}/notes")
def update_history_notes(
    history_id: str,
    payload: HistoryNotesUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = db.scalar(
        select(CookingHistory).where(
            CookingHistory.history_id == history_id,
            CookingHistory.user_id == current_user.user_id,
        )
    )
    if row is None:
        raise BizException(4040, "not found")

    row.cooking_notes = payload.cooking_notes
    db.add(row)
    db.commit()
    db.refresh(row)

    record = _history_record_from_row(db, row)
    return success(record.model_dump())
