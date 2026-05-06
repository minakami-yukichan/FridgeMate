from datetime import date, datetime, timezone
from uuid import uuid4

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _id() -> str:
    return str(uuid4())


def _utc_now_naive() -> datetime:
    # Keep DB DateTime columns naive while avoiding deprecated datetime.utcnow usage.
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_id)
    username: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    email: Mapped[str | None] = mapped_column(String(64), nullable=True)

    preferred_cuisines: Mapped[list[str]] = mapped_column(JSON, default=list)
    preferred_flavors: Mapped[list[str]] = mapped_column(JSON, default=list)
    diet_goal: Mapped[str] = mapped_column(String(16), default="无")
    food_allergies: Mapped[list[str]] = mapped_column(JSON, default=list)
    disliked_ingredients: Mapped[list[str]] = mapped_column(JSON, default=list)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now_naive)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utc_now_naive, onupdate=_utc_now_naive
    )


class Inventory(Base):
    __tablename__ = "inventories"

    inventory_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_id)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.user_id"), index=True)
    ingredient_name: Mapped[str] = mapped_column(String(64), nullable=False)
    ingredient_category: Mapped[str] = mapped_column(String(16), nullable=False)
    quantity: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    purchase_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utc_now_naive, onupdate=_utc_now_naive
    )


class Recipe(Base):
    __tablename__ = "recipes"

    recipe_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_id)
    recipe_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    cuisine_type: Mapped[str] = mapped_column(String(16), nullable=False)
    flavor_type: Mapped[str] = mapped_column(String(16), nullable=False)
    image_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cooking_time: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty_level: Mapped[str] = mapped_column(String(8), nullable=False)
    scene_tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    default_servings: Mapped[int] = mapped_column(Integer, default=2)
    nutrition_info: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[str] = mapped_column(String(36), ForeignKey("recipes.recipe_id"), index=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    quantity: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)


class RecipeStep(Base):
    __tablename__ = "recipe_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[str] = mapped_column(String(36), ForeignKey("recipes.recipe_id"), index=True)
    step: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)


class Favorite(Base):
    __tablename__ = "favorites"

    favorite_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_id)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.user_id"), index=True)
    recipe_id: Mapped[str] = mapped_column(String(36), ForeignKey("recipes.recipe_id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now_naive)


class CookingHistory(Base):
    __tablename__ = "cooking_histories"

    history_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_id)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.user_id"), index=True)
    recipe_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("recipes.recipe_id"), index=True, nullable=True
    )
    private_recipe_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("private_recipes.private_recipe_id"), index=True, nullable=True
    )
    feedback_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cooking_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    inventory_updates_json: Mapped[list[dict]] = mapped_column(JSON, default=list)
    cooked_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now_naive)


class ShoppingItem(Base):
    __tablename__ = "shopping_items"

    item_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_id)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.user_id"), index=True)
    ingredient_name: Mapped[str] = mapped_column(String(64), nullable=False)
    quantity: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    checked: Mapped[bool] = mapped_column(default=False)
    source_recipe_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("recipes.recipe_id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now_naive)


class PrivateRecipe(Base):
    __tablename__ = "private_recipes"

    private_recipe_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_id)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.user_id"), index=True)
    recipe_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    cuisine_type: Mapped[str | None] = mapped_column(String(16), nullable=True)
    flavor_type: Mapped[str | None] = mapped_column(String(16), nullable=True)
    cooking_time: Mapped[int | None] = mapped_column(Integer, nullable=True)
    difficulty_level: Mapped[str | None] = mapped_column(String(8), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now_naive)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utc_now_naive, onupdate=_utc_now_naive
    )


class PrivateRecipeIngredient(Base):
    __tablename__ = "private_recipe_ingredients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    private_recipe_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("private_recipes.private_recipe_id"), index=True
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    quantity: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)


class PrivateRecipeStep(Base):
    __tablename__ = "private_recipe_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    private_recipe_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("private_recipes.private_recipe_id"), index=True
    )
    step: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
