from fastapi import FastAPI, Request, status
from starlette.responses import JSONResponse

from app.api.v1 import api_router
from app.core.exceptions import (
    AssetStorageError,
    AssetTypeValidationError,
    ConflictError,
    InvalidCredentialsError,
    NotFoundError,
    FileTooLargeError,
    RateLimitExceededError,
)

app = FastAPI(
    title="Asset Manager API",
    swagger_ui_parameters={"persistAuthorization": True},
)

app.include_router(api_router)

@app.exception_handler(NotFoundError)
def not_found_error(request: Request, exception: NotFoundError):
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": exception.message})

@app.exception_handler(ConflictError)
def conflict_exception_handler(request: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": exc.message},
    )

@app.exception_handler(InvalidCredentialsError)
def invalid_credentials_error(request: Request, exc: InvalidCredentialsError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_401_UNAUTHORIZED, content={"detail": exc.message})

@app.exception_handler(AssetTypeValidationError)
def asset_type_validation_error(request: Request, exc: AssetTypeValidationError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": exc.message})

@app.exception_handler(AssetStorageError)
def asset_storage_error(request: Request, exc: AssetStorageError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content={"detail": exc.message})

@app.exception_handler(FileTooLargeError)
def file_too_large_error(request: Request, exc: FileTooLargeError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_413_CONTENT_TOO_LARGE, content={"detail": exc.message})

@app.exception_handler(RateLimitExceededError)
def rate_limit_error(request: Request, exc: RateLimitExceededError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_429_TOO_MANY_REQUESTS, content={"detail": exc.message})