from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        if isinstance(exc, RequestValidationError):
            return JSONResponse(status_code=422, content={"detail": exc.errors()})
        if isinstance(exc, HTTPException):
            kwargs: dict = {"status_code": exc.status_code, "content": {"detail": exc.detail}}
            if exc.headers:
                kwargs["headers"] = dict(exc.headers)
            return JSONResponse(**kwargs)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )
