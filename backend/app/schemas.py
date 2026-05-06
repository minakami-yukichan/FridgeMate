from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, model_validator


DietGoal = Literal["减脂", "高蛋白", "清淡", "无"]


class LoginRequest(BaseModel):
    username: str = Field(min_length=2, max_length=20)
    password: str = Field(min_length=6, max_length=32)


class RegisterRequest(LoginRequest):
    email: EmailStr | None = None


class ProfileUpdateRequest(BaseModel):
    preferred_cuisines: list[str] | None = None
    preferred_flavors: list[str] | None = None
    diet_goal: DietGoal | None = None
    food_allergies: list[str] | None = None
    disliked_ingredients: list[str] | None = None


class UserProfile(BaseModel):
    user_id: str
    username: str
    email: str | None
    preferred_cuisines: list[str]
    preferred_flavors: list[str]
    diet_goal: DietGoal
    food_allergies: list[str]
    disliked_ingredients: list[str]


class RegisterData(BaseModel):
    user_id: str
    username: str


class LoginData(BaseModel):
    user_id: str
    username: str
    access_token: str
    token_type: Literal["Bearer"] = "Bearer"
    expires_in: int


IngredientCategory = Literal["蔬菜", "水果", "肉类", "海鲜", "调料", "主食", "饮品", "其他"]
DifficultyLevel = Literal["简单", "中等", "困难"]
InventoryStatus = Literal["fresh", "low", "empty", "expiring", "expired"]


class InventoryAddRequest(BaseModel):
    ingredient_name: str
    ingredient_category: IngredientCategory
    quantity: float = Field(gt=0)
    unit: str
    purchase_date: date | None = None
    expiry_date: date | None = None
    notes: str | None = None


class InventoryUpdateRequest(BaseModel):
    quantity: float | None = Field(default=None, ge=0)
    expiry_date: date | None = None
    notes: str | None = None


class InventoryItem(BaseModel):
    inventory_id: str
    ingredient_name: str
    ingredient_category: IngredientCategory
    quantity: float
    unit: str
    purchase_date: date | None
    expiry_date: date | None
    status: InventoryStatus
    notes: str | None


class InventoryCreateData(BaseModel):
    inventory_id: str
    ingredient_name: str


class PaginatedInventoryData(BaseModel):
    list: list[InventoryItem]
    total: int
    page: int
    page_size: int
    has_more: bool


class RecipeIngredientSchema(BaseModel):
    name: str
    quantity: float
    unit: str


class RecipeSummary(BaseModel):
    recipe_id: str
    recipe_name: str
    cuisine_type: str
    flavor_type: str
    image_url: str | None
    cooking_time: int
    difficulty_level: DifficultyLevel
    scene_tags: list[str]


class RecipeStepSchema(BaseModel):
    step: int
    description: str


class RecipeDetail(RecipeSummary):
    ingredient_list: list[RecipeIngredientSchema]
    cooking_steps: list[RecipeStepSchema]
    missing_ingredients: list[RecipeIngredientSchema]
    match_rate: float
    nutrition_info: dict | None
    is_favorite: bool


class PaginatedRecipeData(BaseModel):
    list: list[RecipeSummary]
    total: int
    page: int
    page_size: int
    has_more: bool


class RecommendationItem(RecipeSummary):
    match_rate: float
    missing_ingredients: list[RecipeIngredientSchema]
    reason: str
    source: Literal["public", "private"] = "public"
    private_recipe_id: str | None = None


class ByInventoryRequest(BaseModel):
    limit: int = 10
    only_in_stock: bool = False
    prioritize_expiring: bool = True


class ByInventoryData(BaseModel):
    recommendations: list[RecommendationItem]
    expiring_alerts: list[InventoryItem]


class HomeOverviewData(BaseModel):
    inventory_summary: dict
    private_recommendations: list[RecommendationItem]
    today_recommendations: list[RecommendationItem]
    expiring_recommendations: list[RecommendationItem]
    personalized_recommendations: list[RecommendationItem]


class FavoriteItem(BaseModel):
    favorite_id: str
    recipe_id: str
    recipe_name: str
    image_url: str | None
    cooking_time: int
    difficulty_level: str
    created_at: str


class PaginatedFavoriteData(BaseModel):
    list: list[FavoriteItem]
    total: int
    page: int
    page_size: int
    has_more: bool


class FavoriteCreateData(BaseModel):
    favorite_id: str


class HistoryAdjustment(BaseModel):
    inventory_id: str
    actual_used: float = Field(gt=0)


class HistoryAddRequest(BaseModel):
    recipe_id: str | None = None
    private_recipe_id: str | None = None
    feedback_score: int | None = Field(default=None, ge=1, le=5)
    adjustments: list[HistoryAdjustment] | None = None
    cooking_notes: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def exactly_one_recipe_ref(self):
        has_pub = bool(self.recipe_id)
        has_priv = bool(self.private_recipe_id)
        if has_pub == has_priv:
            raise ValueError("必须且只能提供 recipe_id 或 private_recipe_id 之一")
        return self


class HistoryRecord(BaseModel):
    history_id: str
    source: Literal["public", "private"] = "public"
    recipe_id: str | None = None
    private_recipe_id: str | None = None
    recipe_name: str
    image_url: str | None
    cooking_time: int
    difficulty_level: str
    feedback_score: int | None
    cooking_notes: str | None = None
    cooked_at: str


class HistoryNotesUpdateRequest(BaseModel):
    cooking_notes: str | None = Field(default=None, max_length=4000)


class PaginatedHistoryData(BaseModel):
    list: list[HistoryRecord]
    total: int
    page: int
    page_size: int
    has_more: bool


class HistoryCreateData(BaseModel):
    history_id: str
    inventory_updates: list[dict]


class DialogueRequest(BaseModel):
    session_id: str | None = None
    message: str


class DialogueData(BaseModel):
    session_id: str
    stage: Literal["clarifying", "result"]
    system_reply: str
    suggested_questions: list[str]
    collected_requirements: dict
    recommendations: list[RecommendationItem] | None


class DialogueInventoryUpdateData(BaseModel):
    updates: list[dict]
    message: str


class ShoppingItemSchema(BaseModel):
    item_id: str
    ingredient_name: str
    quantity: float
    unit: str
    checked: bool
    source_recipe_id: str | None


class PaginatedShoppingData(BaseModel):
    list: list[ShoppingItemSchema]
    total: int
    page: int
    page_size: int
    has_more: bool


class ShoppingAddRequest(BaseModel):
    ingredient_name: str
    quantity: float = Field(gt=0)
    unit: str
    source_recipe_id: str | None = None


class ShoppingCreateData(BaseModel):
    item_id: str


class ShoppingGenerateRequest(BaseModel):
    recipe_id: str | None = None
    combo_recipe_ids: list[str] | None = None
    merge_existing: bool = True


class ShoppingBulkItem(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    quantity: float = Field(gt=0)
    unit: str = Field(min_length=1, max_length=16)


class ShoppingBulkAddRequest(BaseModel):
    """批量加入购物清单（不按菜谱外键关联，适合私房菜缺料等场景）。"""
    items: list[ShoppingBulkItem] = Field(min_length=1, max_length=50)
    merge_existing: bool = True


class PrivateRecipeSummary(BaseModel):
    private_recipe_id: str
    recipe_name: str
    cuisine_type: str | None
    flavor_type: str | None
    cooking_time: int | None
    difficulty_level: str | None
    updated_at: str


class PrivateRecipeDetail(PrivateRecipeSummary):
    notes: str | None
    ingredient_list: list[RecipeIngredientSchema]
    cooking_steps: list[RecipeStepSchema]


class PrivateRecipeUpsertRequest(BaseModel):
    recipe_name: str = Field(min_length=1, max_length=64)
    cuisine_type: str | None = Field(default=None, max_length=16)
    flavor_type: str | None = Field(default=None, max_length=16)
    cooking_time: int | None = Field(default=None, ge=1)
    difficulty_level: DifficultyLevel | None = None
    notes: str | None = Field(default=None, max_length=4000)
    ingredient_list: list[RecipeIngredientSchema] = Field(default_factory=list)
    cooking_steps: list[RecipeStepSchema] = Field(default_factory=list)


class PrivateRecipeCreateData(BaseModel):
    private_recipe_id: str


class PaginatedPrivateRecipeData(BaseModel):
    list: list[PrivateRecipeSummary]
    total: int
    page: int
    page_size: int
    has_more: bool
