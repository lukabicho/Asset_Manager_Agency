from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_project_manager
from app.schemas.project import ProjectResponse, ProjectCreate
from app.managers.project_manager import ProjectManager
from app.tasks.asset_tasks import asset_delete_bulk_task
from app.models.user import User

router = APIRouter(prefix="/agencies/{agency_id}/projects", tags=["Projects"])

@router.post("/", response_model=ProjectResponse)
def create_project(
    agency_id: int,
    project_data: ProjectCreate,
    project_manager: ProjectManager = Depends(get_project_manager),
    current_user: User = Depends(get_current_user)
):
    return project_manager.create_project(agency_id = agency_id, data= project_data, owner_id=current_user.id)

@router.get("/", response_model=list[ProjectResponse])
def list_projects(
        agency_id: int,
        project_manager: ProjectManager = Depends(get_project_manager),
        current_user: User = Depends(get_current_user)
):
    return project_manager.list_projects(agency_id = agency_id, owner_id=current_user.id)

@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
        agency_id: int,
        project_id: int,
        project_manager: ProjectManager = Depends(get_project_manager),
        current_user: User = Depends(get_current_user)
):
    project_manager.delete_project(agency_id=agency_id, project_id=project_id, owner_id=current_user.id)
    asset_delete_bulk_task.delay(
        prefix=f"{agency_id}/{project_id}/assets",
        query={"agency_id": agency_id, "project_id": project_id},
    )