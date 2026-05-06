from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import String, and_, case, func, literal, select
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

# Query param filter must match calc_status return values
STATUS_FILTER_ALLOWED = frozenset({"fresh", "low", "expiring", "expired", "empty"})

# 列表默认排序：有剩余库存优先；分类顺序；同分类按购买日升序（无购买日置后）；再按更新时间
_INV_CATEGORY_ORDER = ("蔬菜", "水果", "肉类", "海鲜", "饮品", "调料", "主食", "其他")
INV_CATEGORY_RANK = {name: i + 1 for i, name in enumerate(_INV_CATEGORY_ORDER)}


def _inventory_list_order_by():
    depleted = case((Inventory.quantity > 0, 0), else_=1)
    cat_whens = tuple(
        (Inventory.ingredient_category == cat, INV_CATEGORY_RANK[cat]) for cat in _INV_CATEGORY_ORDER
    )
    cat_rank = case(*cat_whens, else_=99)
    purchase_null_last = case((Inventory.purchase_date.is_(None), 1), else_=0)
    return (
        depleted.asc(),
        cat_rank.asc(),
        purchase_null_last.asc(),
        Inventory.purchase_date.asc(),
        Inventory.updated_at.desc(),
    )


def derived_status_sql(today: date):
    """SQL expression matching calc_status() branch order (single source of truth for list filter)."""
    window_end = today + timedelta(days=3)
    s = String()
    return case(
        (and_(Inventory.expiry_date.isnot(None), Inventory.expiry_date < today), literal("expired", type_=s)),
        (Inventory.quantity <= 0, literal("empty", type_=s)),
        (
            and_(
                Inventory.expiry_date.isnot(None),
                Inventory.expiry_date >= today,
                Inventory.expiry_date <= window_end,
            ),
            literal("expiring", type_=s),
        ),
        (Inventory.quantity < 2, literal("low", type_=s)),
        else_=literal("fresh", type_=s),
    )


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
    status_key = status.strip() if status else None
    if status_key and status_key not in STATUS_FILTER_ALLOWED:
        raise BizException(4000, "bad request")

    today = date.today()
    derived = derived_status_sql(today)

    conditions: list = [Inventory.user_id == current_user.user_id]
    if category:
        conditions.append(Inventory.ingredient_category == category)
    if keyword:
        conditions.append(Inventory.ingredient_name.like(f"%{keyword}%"))
    if status_key:
        conditions.append(derived == status_key)

    total = db.scalar(select(func.count()).select_from(Inventory).where(*conditions)) or 0

    rows = db.scalars(
        select(Inventory)
        .where(*conditions)
        .order_by(*_inventory_list_order_by())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [to_item(row) for row in rows]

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
