import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.errors import AppError, error_response
from app.routes import router as parcels_router

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Mini Parcel & Status Tracker API",
    description="API for recording parcels and managing strict status transitions.",
    version="1.0.0",
)

if settings.cors_origins_list:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(parcels_router)


@app.exception_handler(AppError)
def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
    return error_response(
        status_code=exc.status_code,
        code=exc.code,
        message=exc.message,
        details=exc.details,
    )


@app.exception_handler(RequestValidationError)
def handle_validation_error(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    details = []
    for err in exc.errors():
        loc = err.get("loc", ())
        if len(loc) > 1 and loc[0] in ("body", "query", "path"):
            field = ".".join(str(part) for part in loc[1:])
        else:
            field = ".".join(str(part) for part in loc) or "request"
        details.append({"field": field, "message": err.get("msg", "Invalid value")})

    return error_response(
        status_code=422,
        code="VALIDATION_ERROR",
        message="Request validation failed",
        details=details,
    )


@app.exception_handler(StarletteHTTPException)
def handle_http_exception(
    _request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    code = "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
    message = (
        "The requested resource was not found"
        if exc.status_code == 404
        else str(exc.detail)
    )
    return error_response(status_code=exc.status_code, code=code, message=message)


@app.exception_handler(Exception)
def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled exception: %s", exc)
    return error_response(
        status_code=500,
        code="INTERNAL_ERROR",
        message="An unexpected internal error occurred",
    )


@app.get("/health", tags=["health"], summary="Health check")
def health() -> dict[str, str]:
    """Return service health status for container orchestration."""
    return {"status": "ok"}
