"""Agency endpoints module."""
from fastapi import APIRouter, Depends, status

from app.managers.agency_manager import AgencyManager
from app.models.user import User
from app.api.deps import get_agency_manager, get_current_user
from app.schemas.agency import AgencyResponse, AgencyCreate, AgencyUpdate
from app.tasks.asset_tasks import asset_delete_bulk_task

router = APIRouter(prefix="/agencies", tags=["Agencies"])

@router.post("/", response_model=AgencyResponse, status_code=status.HTTP_201_CREATED)
def create_agency(data: AgencyCreate, agency_manager: AgencyManager = Depends(get_agency_manager), current_user: User = Depends(get_current_user)):
    return agency_manager.create_agency(data=data, owner_id=current_user.id)

@router.patch("/{agency_id}", response_model=AgencyResponse)
def update_agency(agency_id: int, data: AgencyUpdate, agency_manager: AgencyManager = Depends(get_agency_manager), current_user: User = Depends(get_current_user)):
    return agency_manager.update_agency(agency_id=agency_id, data=data, owner_id=current_user.id)

@router.get("/", response_model=list[AgencyResponse])
def list_agency(agency_manager: AgencyManager = Depends(get_agency_manager), current_user: User = Depends(get_current_user)):
    return agency_manager.list_agencies(owner_id=current_user.id)

@router.delete("/{agency_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_agency(
        agency_id: int,
        current_user: User = Depends(get_current_user),
        agency_manager: AgencyManager = Depends(get_agency_manager),
):
    agency_manager.delete_agency(agency_id=agency_id, owner_id=current_user.id)
    asset_delete_bulk_task.delay(
        prefix=f"{agency_id}",
        query={"agency_id": agency_id},
    )