from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.llm import extract_inventory_delta
from app.models import Inventory, User
from app.response import BizException, success
from app.schemas import (
    InventoryAddRequest,
    InventoryCreateData,
    InventoryItem,
    InventoryUpdateRequest,
    DialogueInventoryUpdateData,
    PaginatedInventoryData,
)

router = APIRouter(prefix="/api/inventory", tags=["库存"])


def calc_status(item: Inventory) -> str:
    today = date.today()
    if item.expiry_date and item.expiry_date < today:
        return "expired"
    if float(item.quantity) <= 0:
        return "empty"
    if item.expiry_date and (item.expiry_date - today).days <= 3:
        return "expiring"
    if float(item.quantity) < 2:
        return "low"
    return "fresh"


def to_item(item: Inventory) -> InventoryItem:
    return InventoryItem(
        inventory_id=item.inventory_id,
        ingredient_name=item.ingredient_name,
        ingredient_category=item.ingredient_category,
        quantity=float(item.quantity),
        unit=item.unit,
        purchase_date=item.purchase_date,
        expiry_date=item.expiry_date,
        status=calc_status(item),
        notes=item.notes,
    )


@router.get("")
def list_inventory(
    category: str | None = Query(default=None),
    status: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Inventory).where(Inventory.user_id == current_user.user_id)
    if category:
        query = query.where(Inventory.ingredient_category == category)
    if keyword:
        query = query.where(Inventory.ingredient_name.like(f"%{keyword}%"))

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(
        query.order_by(Inventory.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [to_item(row) for row in rows]
    if status:
        items = [item for item in items if item.status == status]

    data = PaginatedInventoryData(
        list=items,
        total=total,
        page=page,
        page_size=page_size,
        has_more=page * page_size < total,
    )
    return success(data.model_dump())


@router.post("/add")
def add_inventory(
    payload: InventoryAddRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = Inventory(
        user_id=current_user.user_id,
        ingredient_name=payload.ingredient_name,
        ingredient_category=payload.ingredient_category,
        quantity=payload.quantity,
        unit=payload.unit,
        purchase_date=payload.purchase_date,
        expiry_date=payload.expiry_date,
        notes=payload.notes,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return success(
        InventoryCreateData(
            inventory_id=item.inventory_id, ingredient_name=item.ingredient_name
        ).model_dump()
    )


@router.put("/update/{inventory_id}")
def update_inventory(
    inventory_id: str,
    payload: InventoryUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.scalar(
        select(Inventory).where(
            Inventory.inventory_id == inventory_id, Inventory.user_id == current_user.user_id
        )
    )
    if item is None:
        raise BizException(4040, "not found")

    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(item, key, value)

    db.add(item)
    db.commit()
    db.refresh(item)
    return success(to_item(item).model_dump())


@router.delete("/delete/{inventory_id}")
def delete_inventory(
    inventory_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.scalar(
        select(Inventory).where(
            Inventory.inventory_id == inventory_id, Inventory.user_id == current_user.user_id
        )
    )
    if item is None:
        raise BizException(4040, "not found")

    db.delete(item)
    db.commit()
    return success(None)


@router.post("/dialogue-update")
def dialogue_update(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    text = payload.get("text")
    if not text:
        raise BizException(4000, "bad request")

    updates = extract_inventory_delta(text)
    applied = []
    for upd in updates:
        row = db.scalar(
            select(Inventory).where(
                Inventory.user_id == current_user.user_id,
                Inventory.ingredient_name == upd["ingredient_name"],
                Inventory.unit == upd["unit"],
            )
        )
        if row is None:
            row = Inventory(
                user_id=current_user.user_id,
                ingredient_name=upd["ingredient_name"],
                ingredient_category="其他",
                quantity=max(0.0, upd["delta_quantity"]),
                unit=upd["unit"],
            )
            db.add(row)
            db.flush()
            applied_delta = max(0.0, upd["delta_quantity"])
        else:
            before = float(row.quantity)
            after = max(0.0, before + float(upd["delta_quantity"]))
            row.quantity = after
            applied_delta = round(after - before, 2)
            db.add(row)

        applied.append(
            {
                "inventory_id": row.inventory_id,
                "ingredient_name": row.ingredient_name,
                "delta_quantity": applied_delta,
                "unit": row.unit,
            }
        )

    db.commit()
    data = DialogueInventoryUpdateData(
        updates=applied, message="库存已根据对话内容更新"
    )
    return success(data.model_dump())
