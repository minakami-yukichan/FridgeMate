import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy import inspect, text

from app.database import Base, engine
from app.database import SessionLocal
from app.response import (
    BizException,
    handle_biz_exception,
    handle_fallback_exception,
    handle_http_exception,
    handle_validation_exception,
)
from app.routers.favorites import router as favorites_router
from app.routers.history import router as history_router
from app.routers.home import router as home_router
from app.routers.inventory import router as inventory_router
from app.routers.private_recipe import router as private_recipe_router
from app.routers.recommend_api import router as recommend_router
from app.routers.recipes import router as recipes_router
from app.routers.shopping import router as shopping_router
from app.routers.users import router as users_router
from app.seed_data.load import load_seed_data

logger = logging.getLogger(__name__)


def _ensure_mysql_cooking_notes_column() -> None:
    """已有库无 Alembic：MySQL 下补列 cooking_notes（create_all 不会 ALTER）。"""
    if "mysql" not in str(engine.url):
        return
    try:
        insp = inspect(engine)
        if not insp.has_table("cooking_histories"):
            return
        col_names = {c["name"] for c in insp.get_columns("cooking_histories")}
        if "cooking_notes" in col_names:
            return
        with engine.begin() as conn:
            conn.execute(
                text("ALTER TABLE cooking_histories ADD COLUMN cooking_notes TEXT NULL")
            )
    except Exception as exc:
        logger.warning("无法自动补全 cooking_histories.cooking_notes 列: %s", exc)


def _ensure_mysql_cooking_history_private_recipe() -> None:
    """已有库无 Alembic：支持私人菜谱烹饪记录（recipe_id 可空 + private_recipe_id）。"""
    if "mysql" not in str(engine.url):
        return
    try:
        insp = inspect(engine)
        if not insp.has_table("cooking_histories"):
            return
        col_names = {c["name"] for c in insp.get_columns("cooking_histories")}
        with engine.begin() as conn:
            if "private_recipe_id" not in col_names:
                conn.execute(
                    text(
                        "ALTER TABLE cooking_histories ADD COLUMN private_recipe_id "
                        "VARCHAR(36) NULL, ADD INDEX ix_cooking_histories_private_recipe_id "
                        "(private_recipe_id)"
                    )
                )
            conn.execute(text("ALTER TABLE cooking_histories MODIFY recipe_id VARCHAR(36) NULL"))
            try:
                conn.execute(
                    text(
                        "ALTER TABLE cooking_histories ADD CONSTRAINT "
                        "cooking_histories_ibfk_private_recipe FOREIGN KEY "
                        "(private_recipe_id) REFERENCES private_recipes(private_recipe_id)"
                    )
                )
            except Exception:
                pass
    except Exception as exc:
        logger.warning("无法自动迁移 cooking_histories 私人菜谱字段: %s", exc)


app = FastAPI(title="智能食材菜谱推荐 API", version="1.1.0-mvp")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(BizException, handle_biz_exception)
app.add_exception_handler(RequestValidationError, handle_validation_exception)
app.add_exception_handler(StarletteHTTPException, handle_http_exception)
app.add_exception_handler(Exception, handle_fallback_exception)

app.include_router(users_router)
app.include_router(inventory_router)
app.include_router(recipes_router)
app.include_router(recommend_router)
app.include_router(home_router)
app.include_router(favorites_router)
app.include_router(history_router)
app.include_router(shopping_router)
app.include_router(private_recipe_router)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    _ensure_mysql_cooking_notes_column()
    _ensure_mysql_cooking_history_private_recipe()
    db = SessionLocal()
    try:
        load_seed_data(db)
    finally:
        db.close()


@app.get("/health")
def health():
    return {"code": 0, "message": "ok", "data": {"status": "up"}}
