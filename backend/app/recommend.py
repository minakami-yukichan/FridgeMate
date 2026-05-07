from datetime import date
from itertools import groupby

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Inventory,
    PrivateRecipe,
    PrivateRecipeIngredient,
    Recipe,
    RecipeIngredient,
    User,
)
from app.routers.inventory import to_item
from app.schemas import RecommendationItem, RecipeIngredientSchema, RecipeSummary


def _build_inventory_map(inventory_rows: list[Inventory]) -> dict[tuple[str, str], float]:
    inventory_map: dict[tuple[str, str], float] = {}
    for row in inventory_rows:
        key = (row.ingredient_name, row.unit)
        inventory_map[key] = inventory_map.get(key, 0.0) + float(row.quantity)
    return inventory_map


def _is_expiring(inventory_rows: list[Inventory], ingredient_name: str) -> bool:
    today = date.today()
    for row in inventory_rows:
        if row.ingredient_name != ingredient_name:
            continue
        if row.expiry_date and (row.expiry_date - today).days <= 3:
            return True
    return False


def _score_ingredients(
    ingredients: list[tuple[str, float, str]],
    inventory_rows: list[Inventory],
    cuisine_type: str | None,
    user: User,
) -> tuple[float, list[RecipeIngredientSchema], str, float]:
    inventory_map = _build_inventory_map(inventory_rows)
    total_need = 0.0
    matched = 0.0
    missing: list[RecipeIngredientSchema] = []
    used_expiring = False

    for name, qty, unit in ingredients:
        need = float(qty)
        have = inventory_map.get((name, unit), 0.0)
        total_need += need
        matched += min(need, have)
        if have < need:
            missing.append(RecipeIngredientSchema(name=name, quantity=round(need - have, 2), unit=unit))
        if _is_expiring(inventory_rows, name):
            used_expiring = True

    match_rate = matched / total_need if total_need > 0 else 0.0
    expiring_boost = 1.0 if used_expiring else 0.0
    preference_match = 1.0 if cuisine_type and cuisine_type in (user.preferred_cuisines or []) else 0.0
    score = 0.6 * match_rate + 0.25 * expiring_boost + 0.15 * preference_match

    reason = f"匹配率 {match_rate:.0%}"
    if used_expiring:
        reason += "，可优先消耗临期食材"
    if preference_match > 0:
        reason += "，符合你的菜系偏好"

    return match_rate, missing, reason, score


def score_public_recipe(
    recipe: Recipe, ingredients: list[RecipeIngredient], inventory_rows: list[Inventory], user: User
) -> RecommendationItem:
    ing_rows = [(ing.name, float(ing.quantity), ing.unit) for ing in ingredients]
    match_rate, missing, reason, score = _score_ingredients(
        ing_rows, inventory_rows, recipe.cuisine_type, user
    )

    summary = RecipeSummary(
        recipe_id=recipe.recipe_id,
        recipe_name=recipe.recipe_name,
        cuisine_type=recipe.cuisine_type,
        flavor_type=recipe.flavor_type,
        image_url=recipe.image_url,
        cooking_time=recipe.cooking_time,
        difficulty_level=recipe.difficulty_level,
        scene_tags=recipe.scene_tags or [],
    )
    item = RecommendationItem(
        **summary.model_dump(),
        match_rate=round(match_rate, 4),
        missing_ingredients=missing,
        reason=reason,
        source="public",
        private_recipe_id=None,
    )
    setattr(item, "_score", score)
    return item


def score_private_recipe(
    recipe: PrivateRecipe,
    ingredients: list[PrivateRecipeIngredient],
    inventory_rows: list[Inventory],
    user: User,
) -> RecommendationItem:
    ing_rows = [(ing.name, float(ing.quantity), ing.unit) for ing in ingredients]
    match_rate, missing, reason, score = _score_ingredients(
        ing_rows, inventory_rows, recipe.cuisine_type, user
    )
    reason += "，来自你的私人菜谱"

    cuisine = recipe.cuisine_type or "其他"
    flavor = recipe.flavor_type or "其他"
    cooking_time = int(recipe.cooking_time or 0)
    difficulty = recipe.difficulty_level or "简单"

    summary = RecipeSummary(
        recipe_id=recipe.private_recipe_id,
        recipe_name=recipe.recipe_name,
        cuisine_type=cuisine,
        flavor_type=flavor,
        image_url=None,
        cooking_time=cooking_time,
        difficulty_level=difficulty,
        scene_tags=[],
    )
    item = RecommendationItem(
        **summary.model_dump(),
        match_rate=round(match_rate, 4),
        missing_ingredients=missing,
        reason=reason,
        source="private",
        private_recipe_id=recipe.private_recipe_id,
    )
    setattr(item, "_score", score + 0.02)
    return item


def recommend_by_inventory(
    db: Session,
    user: User,
    limit: int = 10,
    only_in_stock: bool = False,
) -> tuple[list[RecommendationItem], list]:
    inventory_rows = db.scalars(select(Inventory).where(Inventory.user_id == user.user_id)).all()
    expiring_alerts = [to_item(row) for row in inventory_rows if to_item(row).status in ("expiring", "expired")]
    recipes = db.scalars(select(Recipe)).all()
    public_ingredients = db.scalars(select(RecipeIngredient).order_by(RecipeIngredient.recipe_id)).all()
    public_ingredient_map: dict[str, list[RecipeIngredient]] = {
        recipe_id: list(group)
        for recipe_id, group in groupby(public_ingredients, key=lambda ing: ing.recipe_id)
    }
    ranked: list[RecommendationItem] = []
    for recipe in recipes:
        ingredients = public_ingredient_map.get(recipe.recipe_id, [])
        item = score_public_recipe(recipe, ingredients, inventory_rows, user)
        if only_in_stock and item.missing_ingredients:
            continue
        ranked.append(item)

    private_recipes = db.scalars(select(PrivateRecipe).where(PrivateRecipe.user_id == user.user_id)).all()
    private_ingredients = db.scalars(
        select(PrivateRecipeIngredient)
        .where(PrivateRecipeIngredient.private_recipe_id.in_([pr.private_recipe_id for pr in private_recipes]))
        .order_by(PrivateRecipeIngredient.private_recipe_id)
    ).all()
    private_ingredient_map: dict[str, list[PrivateRecipeIngredient]] = {
        recipe_id: list(group)
        for recipe_id, group in groupby(private_ingredients, key=lambda ing: ing.private_recipe_id)
    }
    for pr in private_recipes:
        ingredients = private_ingredient_map.get(pr.private_recipe_id, [])
        item = score_private_recipe(pr, ingredients, inventory_rows, user)
        if only_in_stock and item.missing_ingredients:
            continue
        ranked.append(item)

    ranked.sort(key=lambda x: getattr(x, "_score", 0.0), reverse=True)
    return ranked[: max(1, limit)], expiring_alerts
