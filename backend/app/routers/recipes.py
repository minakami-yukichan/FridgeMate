from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Favorite, Inventory, Recipe, RecipeIngredient, RecipeStep, User
from app.recommend import _build_inventory_map
from app.response import BizException, success
from app.schemas import (
    PaginatedRecipeData,
    RecipeDetail,
    RecipeIngredientSchema,
    RecipeStepSchema,
    RecipeSummary,
)

router = APIRouter(prefix="/api/recipe", tags=["菜谱"])


def to_summary(recipe: Recipe) -> RecipeSummary:
    return RecipeSummary(
        recipe_id=recipe.recipe_id,
        recipe_name=recipe.recipe_name,
        cuisine_type=recipe.cuisine_type,
        flavor_type=recipe.flavor_type,
        image_url=recipe.image_url,
        cooking_time=recipe.cooking_time,
        difficulty_level=recipe.difficulty_level,
        scene_tags=recipe.scene_tags or [],
    )


@router.get("/search")
def search_recipe(
    keyword: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    flavor: str | None = Query(default=None),
    max_time: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = select(Recipe)
    if keyword:
        query = query.where(Recipe.recipe_name.like(f"%{keyword}%"))
    if cuisine:
        query = query.where(Recipe.cuisine_type == cuisine)
    if flavor:
        query = query.where(Recipe.flavor_type == flavor)
    if max_time:
        query = query.where(Recipe.cooking_time <= max_time)

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(
        query.order_by(Recipe.cooking_time.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    data = PaginatedRecipeData(
        list=[to_summary(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        has_more=page * page_size < total,
    )
    return success(data.model_dump())


@router.get("/{recipe_id}")
def get_recipe_detail(
    recipe_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    recipe = db.scalar(select(Recipe).where(Recipe.recipe_id == recipe_id))
    if recipe is None:
        raise BizException(4040, "not found")

    ingredients = db.scalars(
        select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe_id)
    ).all()
    steps = db.scalars(
        select(RecipeStep).where(RecipeStep.recipe_id == recipe_id).order_by(RecipeStep.step.asc())
    ).all()
    inventory_rows = db.scalars(
        select(Inventory).where(Inventory.user_id == current_user.user_id)
    ).all()
    inv_map = _build_inventory_map(inventory_rows)

    missing_ingredients: list[RecipeIngredientSchema] = []
    matched = 0.0
    total_need = 0.0
    for ing in ingredients:
        need = float(ing.quantity)
        have = inv_map.get((ing.name, ing.unit), 0.0)
        total_need += need
        matched += min(need, have)
        if have < need:
            missing_ingredients.append(
                RecipeIngredientSchema(name=ing.name, quantity=round(need - have, 2), unit=ing.unit)
            )
    match_rate = round((matched / total_need) if total_need > 0 else 0.0, 4)

    is_favorite = (
        db.scalar(
            select(Favorite).where(
                Favorite.user_id == current_user.user_id, Favorite.recipe_id == recipe_id
            )
        )
        is not None
    )

    detail = RecipeDetail(
        **to_summary(recipe).model_dump(),
        ingredient_list=[
            RecipeIngredientSchema(
                name=ing.name, quantity=float(ing.quantity), unit=ing.unit
            )
            for ing in ingredients
        ],
        cooking_steps=[
            RecipeStepSchema(step=step.step, description=step.description) for step in steps
        ],
        missing_ingredients=missing_ingredients,
        match_rate=match_rate,
        nutrition_info=recipe.nutrition_info,
        is_favorite=is_favorite,
    )
    return success(detail.model_dump())
