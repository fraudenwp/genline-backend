from typing import Annotated, Dict, Any, List, Optional
from pydantic import BaseModel

from fastapi import APIRouter, Depends, Header, HTTPException, Security, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.crud.auth import AuthCRUD
from src.crud.automation import (
    AutomationCRUD,
    AutomationBlockCRUD,
    AutomationBlockConnectionCRUD,
    AutomationExecutionCRUD,
    AutomationBlockExecutionCRUD,
    GalleryCRUD,
)
from src.models.sqlmodels.automation import (
    Automation,
    AutomationCreate,
    AutomationUpdate,
    AutomationBlock,
    AutomationBlockCreate,
    AutomationBlockUpdate,
    AutomationBlockConnection,
    AutomationBlockConnectionCreate,
    AutomationBlockConnectionUpdate,
    AutomationExecution,
    AutomationBlockExecution,
)
from src.models.sqlmodels.user import User
from src.models.dependency import get_session


class ExecuteAutomationBody(BaseModel):
    starting_block_id: Optional[str] = None
    runtime_input: Optional[Dict[str, Any]] = None


class WebhookTriggerBody(BaseModel):
    prompt: str
    variables: Optional[Dict[str, Any]] = None


class AutomationController:
    tags = ["automation"]
    router = APIRouter(tags=tags)

    @staticmethod
    @router.post("/", response_model=Automation, status_code=status.HTTP_201_CREATED)
    async def create_automation(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        automation_data: AutomationCreate,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationCRUD.create(current_user, automation_data, db)

    @staticmethod
    @router.put(
        "/{automation_id}", response_model=Automation, status_code=status.HTTP_200_OK
    )
    async def update_automation(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        automation_id: str,
        automation_data: AutomationUpdate,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationCRUD.update(
            current_user, automation_id, automation_data, db
        )

    @staticmethod
    @router.delete("/{automation_id}", status_code=status.HTTP_200_OK)
    async def delete_automation(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        automation_id: str,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationCRUD.delete(current_user, automation_id, db)

    @staticmethod
    @router.get(
        "/gallery/",
        response_model=List[AutomationBlockExecution],
        status_code=status.HTTP_200_OK,
    )
    async def get_gallery(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        skip: int = 0,
        limit: int = 20,
        db: AsyncSession = Depends(get_session),
    ):
        return await GalleryCRUD.get_images(current_user, skip, limit, db)

    @staticmethod
    @router.get(
        "/{automation_id}", response_model=Automation, status_code=status.HTTP_200_OK
    )
    async def get_automation(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        automation_id: str,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationCRUD.get_by_id(current_user, automation_id, db)

    @staticmethod
    @router.get("/", response_model=List[Automation], status_code=status.HTTP_200_OK)
    async def get_automations(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        skip: int = 0,
        limit: int = 100,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationCRUD.get_multiple(current_user, skip, limit, db)

    # Block endpoints
    @staticmethod
    @router.post(
        "/block/", response_model=AutomationBlock, status_code=status.HTTP_201_CREATED
    )
    async def create_automation_block(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        block_data: AutomationBlockCreate,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationBlockCRUD.create(current_user, block_data, db)

    @staticmethod
    @router.put(
        "/block/{block_id}",
        response_model=AutomationBlock,
        status_code=status.HTTP_200_OK,
    )
    async def update_automation_block(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        block_id: str,
        block_data: AutomationBlockUpdate,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationBlockCRUD.update(current_user, block_id, block_data, db)

    @staticmethod
    @router.delete("/block/{block_id}", status_code=status.HTTP_200_OK)
    async def delete_automation_block(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        block_id: str,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationBlockCRUD.delete(current_user, block_id, db)

    @staticmethod
    @router.get(
        "/block/{block_id}",
        response_model=AutomationBlock,
        status_code=status.HTTP_200_OK,
    )
    async def get_automation_block(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        block_id: str,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationBlockCRUD.get_by_id(current_user, block_id, db)

    @staticmethod
    @router.get(
        "/{automation_id}/blocks/",
        response_model=List[AutomationBlock],
        status_code=status.HTTP_200_OK,
    )
    async def get_automation_blocks(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        automation_id: str,
        skip: int = 0,
        limit: int = 100,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationBlockCRUD.get_multiple(
            current_user, automation_id, skip, limit, db
        )

    # Connection endpoints
    @staticmethod
    @router.post(
        "/connection/",
        response_model=AutomationBlockConnection,
        status_code=status.HTTP_201_CREATED,
    )
    async def create_automation_block_connection(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        connection_data: AutomationBlockConnectionCreate,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationBlockConnectionCRUD.create(
            current_user, connection_data, db
        )

    @staticmethod
    @router.put(
        "/connection/{connection_id}",
        response_model=AutomationBlockConnection,
        status_code=status.HTTP_200_OK,
    )
    async def update_automation_block_connection(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        connection_id: str,
        connection_data: AutomationBlockConnectionUpdate,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationBlockConnectionCRUD.update(
            current_user, connection_id, connection_data, db
        )

    @staticmethod
    @router.delete("/connection/{connection_id}", status_code=status.HTTP_200_OK)
    async def delete_automation_block_connection(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        connection_id: str,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationBlockConnectionCRUD.delete(
            current_user, connection_id, db
        )

    @staticmethod
    @router.get(
        "/connection/{connection_id}",
        response_model=AutomationBlockConnection,
        status_code=status.HTTP_200_OK,
    )
    async def get_automation_block_connection(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        connection_id: str,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationBlockConnectionCRUD.get_by_id(
            current_user, connection_id, db
        )

    @staticmethod
    @router.get(
        "/{automation_id}/connections/",
        response_model=List[AutomationBlockConnection],
        status_code=status.HTTP_200_OK,
    )
    async def get_automation_block_connections(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        automation_id: str,
        skip: int = 0,
        limit: int = 100,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationBlockConnectionCRUD.get_multiple(
            current_user, automation_id, skip, limit, db
        )

    # Execution endpoints
    @staticmethod
    @router.post("/{automation_id}/execute", status_code=status.HTTP_202_ACCEPTED)
    async def execute_automation(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        automation_id: str,
        body: Optional[ExecuteAutomationBody] = None,
        db: AsyncSession = Depends(get_session),
    ):
        """
        Execute an automation workflow.

        Returns immediately after queueing the execution task.
        """
        # Dynamic import to avoid circular dependency
        from src.tasks.categories.automation.execute_automation import (
            execute_automation_task,
        )

        # Verify automation exists and belongs to user

        # Queue execution task
        await execute_automation_task.kiq(
            automation_id=automation_id,
            user_id=current_user.id,
            starting_block_id=body.starting_block_id if body else None,
            runtime_input=body.runtime_input if body else None,
        )

        return {
            "message": "Automation execution queued successfully",
            "automation_id": automation_id,
            "status": "queued",
        }

    @staticmethod
    @router.get(
        "/{automation_id}/executions/",
        response_model=List[AutomationExecution],
        status_code=status.HTTP_200_OK,
    )
    async def get_automation_executions(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        automation_id: str,
        skip: int = 0,
        limit: int = 50,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationExecutionCRUD.get_by_automation_id(
            current_user, automation_id, skip, limit, db
        )

    @staticmethod
    @router.get(
        "/executions/{execution_id}/block-executions/",
        response_model=List[AutomationBlockExecution],
        status_code=status.HTTP_200_OK,
    )
    async def get_block_executions(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        execution_id: str,
        db: AsyncSession = Depends(get_session),
    ):
        return await AutomationBlockExecutionCRUD.get_by_execution_id(
            current_user, execution_id, db
        )

    @staticmethod
    @router.post("/templates/seed", status_code=status.HTTP_202_ACCEPTED)
    async def seed_templates(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
    ):
        """
        Queue a background task that creates pre-built automation templates
        for the current user. Safe to call multiple times — existing templates
        are skipped.
        """
        from src.tasks.categories.templates.seed_templates import seed_templates_task

        await seed_templates_task.kiq(user_id=current_user.id)
        return {"message": "Template seeding queued", "status": "queued"}

    @staticmethod
    @router.post("/{automation_id}/webhook", status_code=status.HTTP_202_ACCEPTED)
    async def webhook_trigger(
        automation_id: str,
        body: WebhookTriggerBody,
        authorization: Optional[str] = Header(default=None),
        db: AsyncSession = Depends(get_session),
    ):
        """
        Trigger an automation via webhook.
        Requires: Authorization: Bearer <webhook_secret>

        Request body: { "prompt": "..." }
        """
        from sqlalchemy import select as sa_select
        from src.tasks.categories.automation.execute_automation import (
            execute_automation_task,
        )

        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing webhook secret",
            )

        provided_secret = authorization.removeprefix("Bearer ").strip()

        result = await db.execute(
            sa_select(Automation).where(Automation.id == automation_id)
        )
        automation = result.scalar_one_or_none()
        if not automation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Automation not found"
            )

        if automation.webhook_secret != provided_secret:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Invalid webhook secret"
            )

        await execute_automation_task.kiq(
            automation_id=automation_id,
            user_id=automation.user_id,
            runtime_input={"prompt": body.prompt},
        )

        return {
            "message": "Automation triggered via webhook",
            "automation_id": automation_id,
            "status": "queued",
        }
