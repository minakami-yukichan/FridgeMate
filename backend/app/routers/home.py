from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Inventory, User
from app.recommend import recommend_by_inventory
from app.response import success
from app.routers.inventory import calc_status
from app.schemas import HomeOverviewData

router = APIRouter(prefix="/api/home", tags=["首页"])


@router.get("/overview")
def overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inventory_rows = db.scalars(select(Inventory).where(Inventory.user_id == current_user.user_id)).all()
    total_items = len(inventory_rows)
    expiring_count = 0
    low_stock_count = 0
    for row in inventory_rows:
        status = calc_status(row)
        if status in ("expiring", "expired"):
            expiring_count += 1
        if status == "low":
            low_stock_count += 1

    recommendations, _ = recommend_by_inventory(db, current_user, limit=30, only_in_stock=False)
    public = [r for r in recommendations if r.source != "private"]
    private = [r for r in recommendations if r.source == "private"]
    expiring_recommendations = [r for r in public if "临期" in r.reason][:4]
    personalized_recommendations = [r for r in public if "偏好" in r.reason][:4]
    today_recommendations = public[:4]
    private_recommendations = private[:4]
    data = HomeOverviewData(
        inventory_summary={
            "total_items": total_items,
            "expiring_count": expiring_count,
            "low_stock_count": low_stock_count,
        },
        private_recommendations=private_recommendations,
        today_recommendations=today_recommendations,
        expiring_recommendations=expiring_recommendations,
        personalized_recommendations=personalized_recommendations,
    )
    return success(data.model_dump())
