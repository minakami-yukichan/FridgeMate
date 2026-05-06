from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import PrivateRecipe, PrivateRecipeIngredient, PrivateRecipeStep, User
from app.response import BizException, success
from app.schemas import (
    PaginatedPrivateRecipeData,
    PrivateRecipeCreateData,
    PrivateRecipeDetail,
    PrivateRecipeSummary,
    PrivateRecipeUpsertRequest,
    RecipeIngredientSchema,
    RecipeStepSchema,
)

router = APIRouter(prefix="/api/private-recipe", tags=["私人菜谱"])


def _to_summary(r: PrivateRecipe) -> PrivateRecipeSummary:
    return PrivateRecipeSummary(
        private_recipe_id=r.private_recipe_id,
        recipe_name=r.recipe_name,
        cuisine_type=r.cuisine_type,
        flavor_type=r.flavor_type,
        cooking_time=r.cooking_time,
        difficulty_level=r.difficulty_level,
        updated_at=r.updated_at.isoformat() if r.updated_at else "",
    )


def _load_detail(pr: PrivateRecipe, ingredients: list, steps: list) -> PrivateRecipeDetail:
    return PrivateRecipeDetail(
        **_to_summary(pr).model_dump(),
        notes=pr.notes,
        ingredient_list=[
            RecipeIngredientSchema(name=i.name, quantity=float(i.quantity), unit=i.unit)
            for i in ingredients
        ],
        cooking_steps=[
            RecipeStepSchema(step=s.step, description=s.description) for s in steps
        ],
    )


def _replace_children(
    db: Session, private_recipe_id: str, payload: PrivateRecipeUpsertRequest
) -> None:
    for row in db.scalars(
        select(PrivateRecipeIngredient).where(
            PrivateRecipeIngredient.private_recipe_id == private_recipe_id
        )
    ).all():
        db.delete(row)
    for row in db.scalars(
        select(PrivateRecipeStep).where(PrivateRecipeStep.private_recipe_id == private_recipe_id)
    ).all():
        db.delete(row)
    db.flush()

    for ing in payload.ingredient_list:
        db.add(
            PrivateRecipeIngredient(
                private_recipe_id=private_recipe_id,
                name=ing.name,
                quantity=ing.quantity,
                unit=ing.unit,
            )
        )
    for st in sorted(payload.cooking_steps, key=lambda x: x.step):
        db.add(
            PrivateRecipeStep(
                private_recipe_id=private_recipe_id,
                step=st.step,
                description=st.description,
            )
        )


@router.get("")
def list_private_recipes(
    keyword: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    base = select(PrivateRecipe).where(PrivateRecipe.user_id == current_user.user_id)
    if keyword:
        base = base.where(PrivateRecipe.recipe_name.like(f"%{keyword}%"))

    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.order_by(PrivateRecipe.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    data = PaginatedPrivateRecipeData(
        list=[_to_summary(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        has_more=page * page_size < total,
    )
    return success(data.model_dump())


@router.post("")
def create_private_recipe(
    payload: PrivateRecipeUpsertRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pr = PrivateRecipe(
        user_id=current_user.user_id,
        recipe_name=payload.recipe_name,
        cuisine_type=payload.cuisine_type,
        flavor_type=payload.flavor_type,
        cooking_time=payload.cooking_time,
        difficulty_level=payload.difficulty_level,
        notes=payload.notes,
    )
    db.add(pr)
    db.flush()
    _replace_children(db, pr.private_recipe_id, payload)
    db.commit()
    db.refresh(pr)
    return success(
        PrivateRecipeCreateData(private_recipe_id=pr.private_recipe_id).model_dump()
    )


@router.get("/{private_recipe_id}")
def get_private_recipe(
    private_recipe_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pr = db.scalar(
        select(PrivateRecipe).where(
            PrivateRecipe.private_recipe_id == private_recipe_id,
            PrivateRecipe.user_id == current_user.user_id,
        )
    )
    if pr is None:
        raise BizException(4040, "not found")

    ingredients = db.scalars(
        select(PrivateRecipeIngredient).where(
            PrivateRecipeIngredient.private_recipe_id == private_recipe_id
        )
    ).all()
    steps = db.scalars(
        select(PrivateRecipeStep)
        .where(PrivateRecipeStep.private_recipe_id == private_recipe_id)
        .order_by(PrivateRecipeStep.step.asc())
    ).all()
    return success(_load_detail(pr, ingredients, steps).model_dump())


@router.put("/{private_recipe_id}")
def update_private_recipe(
    private_recipe_id: str,
    payload: PrivateRecipeUpsertRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pr = db.scalar(
        select(PrivateRecipe).where(
            PrivateRecipe.private_recipe_id == private_recipe_id,
            PrivateRecipe.user_id == current_user.user_id,
        )
    )
    if pr is None:
        raise BizException(4040, "not found")

    pr.recipe_name = payload.recipe_name
    pr.cuisine_type = payload.cuisine_type
    pr.flavor_type = payload.flavor_type
    pr.cooking_time = payload.cooking_time
    pr.difficulty_level = payload.difficulty_level
    pr.notes = payload.notes
    db.add(pr)
    _replace_children(db, private_recipe_id, payload)
    db.commit()
    db.refresh(pr)

    ingredients = db.scalars(
        select(PrivateRecipeIngredient).where(
            PrivateRecipeIngredient.private_recipe_id == private_recipe_id
        )
    ).all()
    steps = db.scalars(
        select(PrivateRecipeStep)
        .where(PrivateRecipeStep.private_recipe_id == private_recipe_id)
        .order_by(PrivateRecipeStep.step.asc())
    ).all()
    return success(_load_detail(pr, ingredients, steps).model_dump())


@router.delete("/{private_recipe_id}")
def delete_private_recipe(
    private_recipe_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pr = db.scalar(
        select(PrivateRecipe).where(
            PrivateRecipe.private_recipe_id == private_recipe_id,
            PrivateRecipe.user_id == current_user.user_id,
        )
    )
    if pr is None:
        raise BizException(4040, "not found")

    for row in db.scalars(
        select(PrivateRecipeIngredient).where(
            PrivateRecipeIngredient.private_recipe_id == private_recipe_id
        )
    ).all():
        db.delete(row)
    for row in db.scalars(
        select(PrivateRecipeStep).where(PrivateRecipeStep.private_recipe_id == private_recipe_id)
    ).all():
        db.delete(row)
    db.delete(pr)
    db.commit()
    return success(None)
