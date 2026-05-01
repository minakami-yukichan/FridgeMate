from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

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
from app.routers.recommend_api import router as recommend_router
from app.routers.recipes import router as recipes_router
from app.routers.shopping import router as shopping_router
from app.routers.users import router as users_router
from app.seed_data.load import load_seed_data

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


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        load_seed_data(db)
    finally:
        db.close()


@app.get("/health")
def health():
    return {"code": 0, "message": "ok", "data": {"status": "up"}}
