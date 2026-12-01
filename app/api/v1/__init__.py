from fastapi import APIRouter, Depends

from app.api.deps import rate_limit
from app.api.v1.endpoints import agency, assets, auth, project

api_router = APIRouter(
    prefix="/api/v1",
    dependencies=[Depends(rate_limit())],
)

api_router.include_router(auth.router)
api_router.include_router(agency.router)
api_router.include_router(project.router)
api_router.include_router(assets.router)