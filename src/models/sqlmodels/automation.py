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
    webhook_secret: str = Field(default_factory=lambda: str(uuid4()))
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


# ========== Automation Execution Models ==========

class AutomationExecutionBase(SQLModel):
    automation_id: str = Field(foreign_key="automation.id", ondelete="CASCADE")
    status: str = Field(default="running", description="running, completed, failed")
    error_message: Optional[str] = None

class AutomationExecution(AutomationExecutionBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    user_id: str = Field(foreign_key="user.id")

class AutomationExecutionCreate(AutomationExecutionBase):
    pass

class AutomationExecutionUpdate(SQLModel):
    status: Optional[str] = None
    error_message: Optional[str] = None
    completed_at: Optional[datetime] = None


class AutomationBlockExecutionBase(SQLModel):
    execution_id: str = Field(foreign_key="automationexecution.id", ondelete="CASCADE")
    block_id: str = Field(foreign_key="automationblock.id", ondelete="CASCADE")
    status: str = Field(default="running", description="running, completed, failed")
    input_data: Optional[Dict] = Field(default=None, sa_column=Column(JSON, nullable=True))
    output_data: Optional[Dict] = Field(default=None, sa_column=Column(JSON, nullable=True))
    error_message: Optional[str] = None

class AutomationBlockExecution(AutomationBlockExecutionBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

class AutomationBlockExecutionCreate(AutomationBlockExecutionBase):
    pass

class AutomationBlockExecutionUpdate(SQLModel):
    status: Optional[str] = None
    output_data: Optional[Dict] = None
    error_message: Optional[str] = None
    completed_at: Optional[datetime] = None