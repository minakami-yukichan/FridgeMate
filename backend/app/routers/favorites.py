from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Favorite, Recipe, User
from app.response import BizException, success
from app.schemas import FavoriteCreateData, FavoriteItem, PaginatedFavoriteData

router = APIRouter(prefix="/api/favorite", tags=["收藏"])


@router.get("/list")
def list_favorites(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    base = select(Favorite).where(Favorite.user_id == current_user.user_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    favorites = db.scalars(
        base.order_by(Favorite.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    recipe_ids = [f.recipe_id for f in favorites]
    recipe_map = {
        r.recipe_id: r
        for r in db.scalars(select(Recipe).where(Recipe.recipe_id.in_(recipe_ids))).all()
    } if recipe_ids else {}

    items: list[FavoriteItem] = []
    for fav in favorites:
        recipe = recipe_map.get(fav.recipe_id)
        if recipe is None:
            continue
        items.append(
            FavoriteItem(
                favorite_id=fav.favorite_id,
                recipe_id=recipe.recipe_id,
                recipe_name=recipe.recipe_name,
                image_url=recipe.image_url,
                cooking_time=recipe.cooking_time,
                difficulty_level=recipe.difficulty_level,
                created_at=fav.created_at.isoformat(),
            )
        )

    data = PaginatedFavoriteData(
        list=items,
        total=total,
        page=page,
        page_size=page_size,
        has_more=page * page_size < total,
    )
    return success(data.model_dump())


@router.post("/add")
def add_favorite(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    recipe_id = payload.get("recipe_id")
    if not recipe_id:
        raise BizException(4000, "bad request")
    recipe = db.scalar(select(Recipe).where(Recipe.recipe_id == recipe_id))
    if recipe is None:
        raise BizException(4040, "not found")

    existing = db.scalar(
        select(Favorite).where(
            Favorite.user_id == current_user.user_id,
            Favorite.recipe_id == recipe_id,
        )
    )
    if existing:
        return success(FavoriteCreateData(favorite_id=existing.favorite_id).model_dump())

    fav = Favorite(user_id=current_user.user_id, recipe_id=recipe_id)
    db.add(fav)
    db.commit()
    db.refresh(fav)
    return success(FavoriteCreateData(favorite_id=fav.favorite_id).model_dump())


@router.delete("/remove/{favorite_id}")
def remove_favorite(
    favorite_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    fav = db.scalar(
        select(Favorite).where(
            Favorite.user_id == current_user.user_id,
            or_(Favorite.favorite_id == favorite_id, Favorite.recipe_id == favorite_id),
        )
    )
    if fav is None:
        raise BizException(4040, "not found")
    db.delete(fav)
    db.commit()
    return success(None)
