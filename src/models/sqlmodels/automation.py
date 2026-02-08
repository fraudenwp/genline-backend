from datetime import datetime
from typing import TYPE_CHECKING, Dict, List, Optional
from uuid import uuid4
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.sql.schema import ForeignKey
from sqlmodel import Column, Field, Relationship, SQLModel

class AutomationBase(SQLModel):
    name: str
    description: Optional[str] = None

class Automation(AutomationBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now)
    user_id: str = Field(foreign_key="user.id")

    updated_at: Optional[datetime] = Field(
        default=None,
        sa_column_kwargs=dict(onupdate=datetime.now),
    )

class AutomationCreate(AutomationBase):
    pass

class AutomationUpdate(AutomationBase):
    pass

class AutomationBlockBase(SQLModel):
    type: str = Field(..., description="Type of the block, e.g., 'trigger', 'action', 'condition'")
    config: Dict = Field(sa_column=Column(JSON, nullable=False))
    automation_id: str = Field(foreign_key="automation.id", ondelete="CASCADE") 

class AutomationBlock(AutomationBlockBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: Optional[datetime] = Field(
        default=None,
        sa_column_kwargs=dict(onupdate=datetime.now),
    )

class AutomationBlockCreate(AutomationBlockBase):
    pass

class AutomationBlockUpdate(SQLModel):
    type: Optional[str] = None
    config: Optional[Dict] = None

class AutomationBlockConnectionBase(SQLModel):
    from_block_id: str = Field(..., foreign_key="automationblock.id", ondelete="CASCADE")
    to_block_id: str = Field(..., foreign_key="automationblock.id", ondelete="CASCADE")

class AutomationBlockConnection(AutomationBlockConnectionBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: Optional[datetime] = Field(
        default=None,
        sa_column_kwargs=dict(onupdate=datetime.now),
    )

class AutomationBlockConnectionCreate(AutomationBlockConnectionBase):
    pass

class AutomationBlockConnectionUpdate(SQLModel):
    from_block_id: Optional[str] = None
    to_block_id: Optional[str] = None