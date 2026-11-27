from fastapi import FastAPI, Request, status
from starlette.responses import JSONResponse

from app.api.v1.endpoints import auth, agency, project, assets
from app.core.exceptions import NotFoundError, ConflictError

app = FastAPI(title="Asset Manager API", swagger_ui_parameters={"persistAuthorization": True})

@app.get("/health")
def health():
    return {"status": "ok"}

app.include_router(auth.router, prefix="/api/v1")
app.include_router(agency.router, prefix="/api/v1")
app.include_router(project.router, prefix="/api/v1")
app.include_router(assets.router, prefix="/api/v1")

@app.exception_handler(NotFoundError)
def not_found_error(request: Request, exception: NotFoundError):
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": exception.message})

@app.exception_handler(ConflictError)
def conflict_exception_handler(request: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": exc.message},
    )