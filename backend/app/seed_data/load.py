import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Recipe, RecipeIngredient, RecipeStep


def load_seed_data(db: Session) -> None:
    has_recipe = db.scalar(select(Recipe.recipe_id).limit(1))
    if has_recipe:
        return

    seed_path = Path(__file__).resolve().parent / "recipes.json"
    payload = json.loads(seed_path.read_text(encoding="utf-8"))

    for recipe_data in payload:
        recipe = Recipe(
            recipe_name=recipe_data["recipe_name"],
            cuisine_type=recipe_data["cuisine_type"],
            flavor_type=recipe_data["flavor_type"],
            image_url=recipe_data.get("image_url"),
            cooking_time=recipe_data["cooking_time"],
            difficulty_level=recipe_data["difficulty_level"],
            scene_tags=recipe_data.get("scene_tags", []),
            default_servings=recipe_data.get("default_servings", 2),
            nutrition_info=recipe_data.get("nutrition_info"),
        )
        db.add(recipe)
        db.flush()

        for ing in recipe_data.get("ingredient_list", []):
            db.add(
                RecipeIngredient(
                    recipe_id=recipe.recipe_id,
                    name=ing["name"],
                    quantity=ing["quantity"],
                    unit=ing["unit"],
                )
            )

        for step in recipe_data.get("cooking_steps", []):
            db.add(
                RecipeStep(
                    recipe_id=recipe.recipe_id,
                    step=step["step"],
                    description=step["description"],
                )
            )

    db.commit()
