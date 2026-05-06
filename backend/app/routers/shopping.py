from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import RecipeIngredient, ShoppingItem, User
from app.response import BizException, success
from app.schemas import (
    PaginatedShoppingData,
    ShoppingAddRequest,
    ShoppingBulkAddRequest,
    ShoppingCreateData,
    ShoppingGenerateRequest,
    ShoppingItemSchema,
)

router = APIRouter(prefix="/api/shopping-list", tags=["购物清单"])


def to_item_schema(item: ShoppingItem) -> ShoppingItemSchema:
    return ShoppingItemSchema(
        item_id=item.item_id,
        ingredient_name=item.ingredient_name,
        quantity=float(item.quantity),
        unit=item.unit,
        checked=bool(item.checked),
        source_recipe_id=item.source_recipe_id,
    )


@router.get("")
def list_shopping_items(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    base = select(ShoppingItem).where(ShoppingItem.user_id == current_user.user_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.order_by(ShoppingItem.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    data = PaginatedShoppingData(
        list=[to_item_schema(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        has_more=page * page_size < total,
    )
    return success(data.model_dump())


@router.post("")
def add_shopping_item(
    payload: ShoppingAddRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = ShoppingItem(
        user_id=current_user.user_id,
        ingredient_name=payload.ingredient_name,
        quantity=payload.quantity,
        unit=payload.unit,
        source_recipe_id=payload.source_recipe_id,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return success(ShoppingCreateData(item_id=item.item_id).model_dump())


@router.post("/bulk")
def bulk_add_shopping_items(
    payload: ShoppingBulkAddRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    merged: dict[tuple[str, str], float] = {}
    for it in payload.items:
        key = (it.name.strip(), it.unit.strip())
        merged[key] = merged.get(key, 0.0) + float(it.quantity)

    created: list[ShoppingItemSchema] = []
    merged_into: list[ShoppingItemSchema] = []

    for (name, unit), qty in merged.items():
        if qty <= 0:
            continue
        existing = None
        if payload.merge_existing:
            existing = db.scalar(
                select(ShoppingItem).where(
                    ShoppingItem.user_id == current_user.user_id,
                    ShoppingItem.ingredient_name == name,
                    ShoppingItem.unit == unit,
                )
            )
        if existing:
            existing.quantity = round(float(existing.quantity) + float(qty), 2)
            db.add(existing)
            merged_into.append(to_item_schema(existing))
            continue

        new_item = ShoppingItem(
            user_id=current_user.user_id,
            ingredient_name=name,
            quantity=float(qty),
            unit=unit,
            source_recipe_id=None,
        )
        db.add(new_item)
        db.flush()
        created.append(to_item_schema(new_item))

    db.commit()
    return success(
        {
            "created_count": len(created),
            "merged_count": len(merged_into),
            "created_items": [x.model_dump() for x in created],
            "merged_items": [x.model_dump() for x in merged_into],
        }
    )


@router.post("/generate")
def generate_shopping_items(
    payload: ShoppingGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    recipe_ids = []
    if payload.recipe_id:
        recipe_ids.append(payload.recipe_id)
    if payload.combo_recipe_ids:
        recipe_ids.extend(payload.combo_recipe_ids)
    if not recipe_ids:
        raise BizException(4000, "bad request")

    ingredients = db.scalars(
        select(RecipeIngredient).where(RecipeIngredient.recipe_id.in_(recipe_ids))
    ).all()
    created_items: list[ShoppingItemSchema] = []
    merged_items: list[ShoppingItemSchema] = []

    for ing in ingredients:
        existing = None
        if payload.merge_existing:
            existing = db.scalar(
                select(ShoppingItem).where(
                    ShoppingItem.user_id == current_user.user_id,
                    ShoppingItem.ingredient_name == ing.name,
                    ShoppingItem.unit == ing.unit,
                )
            )
        if existing:
            existing.quantity = float(existing.quantity) + float(ing.quantity)
            db.add(existing)
            merged_items.append(to_item_schema(existing))
            continue

        new_item = ShoppingItem(
            user_id=current_user.user_id,
            ingredient_name=ing.name,
            quantity=float(ing.quantity),
            unit=ing.unit,
            source_recipe_id=ing.recipe_id,
        )
        db.add(new_item)
        db.flush()
        created_items.append(to_item_schema(new_item))

    db.commit()
    return success(
        {
            "created_items": [x.model_dump() for x in created_items],
            "merged_items": [x.model_dump() for x in merged_items],
        }
    )


@router.put("/{item_id}")
def update_shopping_item(
    item_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.scalar(
        select(ShoppingItem).where(
            ShoppingItem.item_id == item_id, ShoppingItem.user_id == current_user.user_id
        )
    )
    if item is None:
        raise BizException(4040, "not found")

    if "quantity" in payload and payload["quantity"] is not None:
        item.quantity = max(0.0, float(payload["quantity"]))
    if "checked" in payload and payload["checked"] is not None:
        item.checked = bool(payload["checked"])
    db.add(item)
    db.commit()
    db.refresh(item)
    return success(to_item_schema(item).model_dump())


@router.delete("/{item_id}")
def delete_shopping_item(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.scalar(
        select(ShoppingItem).where(
            ShoppingItem.item_id == item_id, ShoppingItem.user_id == current_user.user_id
        )
    )
    if item is None:
        raise BizException(4040, "not found")
    db.delete(item)
    db.commit()
    return success(None)
