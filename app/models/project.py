from typing import TYPE_CHECKING

from sqlalchemy import String, ForeignKey, DateTime, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime

from app.database.session import Base

if TYPE_CHECKING:
    from app.models.agency import Agency

class Project(Base):

    __tablename__ = "projects"
    __table_args__ = (UniqueConstraint("agency_id", "name", name="unique_agency"),) #ensures uniqueness of a project name

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    agency_id: Mapped[int] = mapped_column(ForeignKey("agencies.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    agency: Mapped["Agency"] = relationship("Agency", back_populates="projects")