"""Project manager module"""
import uuid

from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.managers.agency_manager import AgencyManager
from app.schemas.project import ProjectCreate
from app.models.project import Project
from app.core.exceptions import ProjectNotFoundError, ProjectAlreadyExistsError


class ProjectManager:
    def __init__(self, db: Session):
        self.db = db
        self.agency_manager = AgencyManager(db)

    def create_project(self, agency_id: int, data: ProjectCreate, owner_id: uuid.UUID):
        """Creates a new project"""
        agency = self.agency_manager.agency_owner_validation(agency_id = agency_id, owner_id = owner_id)
        project = Project(name = data.name, agency_id = agency.id)
        self.db.add(project)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ProjectAlreadyExistsError(f"Project '{data.name}' already exists in this agency")
        self.db.refresh(project)
        return project

    def project_owner_validation(self, agency_id: int, project_id: int, owner_id: uuid.UUID):
        """Validates project owner"""
        agency = self.agency_manager.agency_owner_validation(agency_id = agency_id, owner_id = owner_id)
        query = select(Project).where(Project.id == project_id, Project.agency_id == agency.id)
        project = self.db.scalar(query)
        if project is None:
            raise ProjectNotFoundError(f"Project with id {project_id} does not exist")
        return project

    def list_projects(
            self,
            agency_id: int,
            owner_id: uuid.UUID,
    ):
        """Lists projects belonging to an agency"""
        self.agency_manager.agency_owner_validation(agency_id = agency_id, owner_id = owner_id)
        query = select(Project).where(Project.agency_id == agency_id).order_by(Project.created_at.desc())
        return list(self.db.scalars(query).all())

    def delete_project(self, agency_id: int, project_id: int, owner_id: uuid.UUID):
        """Deletes an existing project"""
        project = self.project_owner_validation(agency_id = agency_id, project_id = project_id, owner_id = owner_id)
        self.db.delete(project)
        self.db.commit()