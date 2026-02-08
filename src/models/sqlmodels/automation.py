from datetime import datetime
from typing import TYPE_CHECKING, List, Optional
from uuid import uuid4

from sqlalchemy.dialects.postgresql import ENUM as pgEnum
from sqlalchemy.sql.schema import ForeignKey
from sqlmodel import Column, Field, Relationship, SQLModel

class AutomationBase(SQLModel):
    name: str
    description: Optional[str] = None
    user_id: str = Field(foreign_key="user.id")

class Automation(AutomationBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: Optional[datetime] = Field(
        default=None,
        sa_column_kwargs=dict(onupdate=datetime.now),
    )

class AutomationCreate(AutomationBase):
    pass

class AutomationUpdate(AutomationBase):
    pass