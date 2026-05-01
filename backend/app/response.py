from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class BizException(Exception):
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def success(data=None, message: str = "ok"):
    return {"code": 0, "message": message, "data": data}


async def handle_biz_exception(_: Request, exc: BizException):
    return JSONResponse(
        status_code=200, content={"code": exc.code, "message": exc.message, "data": None}
    )


async def handle_validation_exception(_: Request, __: RequestValidationError):
    return JSONResponse(
        status_code=200,
        content={"code": 4000, "message": "bad request", "data": None},
    )


async def handle_http_exception(_: Request, exc: StarletteHTTPException):
    if exc.status_code == 401:
        return JSONResponse(
            status_code=200,
            content={"code": 4010, "message": "unauthorized", "data": None},
        )
    if exc.status_code == 404:
        return JSONResponse(
            status_code=200,
            content={"code": 4040, "message": "not found", "data": None},
        )
    return JSONResponse(
        status_code=200,
        content={"code": 5001, "message": "internal server error", "data": None},
    )


async def handle_fallback_exception(_: Request, __: Exception):
    return JSONResponse(
        status_code=200,
        content={"code": 5001, "message": "internal server error", "data": None},
    )
