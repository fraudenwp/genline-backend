from fastapi import HTTPException, status
from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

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
from src.utils.logger import logger


class AutomationCRUD:
    @staticmethod
    async def create(
        current_user: User,
        automation_data: AutomationCreate,
        db: AsyncSession,
    ):
        try:
            new_automation = Automation(
                **automation_data.model_dump(), user_id=current_user.id
            )
            db.add(new_automation)
            await db.commit()
            return new_automation
        except Exception as e:
            await db.rollback()
            logger.error(f"Error creating automation: {e}")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    @staticmethod
    async def update(
        current_user: User,
        automation_id: str,
        automation_data: AutomationUpdate,
        db: AsyncSession,
    ):
        try:
            stmt = (
                update(Automation)
                .where(
                    Automation.id == automation_id,
                    Automation.user_id == current_user.id,
                )
                .values(**automation_data.model_dump(exclude_unset=True))
                .returning(Automation)
            )
            result = await db.execute(stmt)
            await db.commit()
            updated_automation = result.scalar_one_or_none()
            if not updated_automation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Automation not found",
                )
            return updated_automation
        except HTTPException:
            raise
        except Exception as e:
            await db.rollback()
            logger.error(f"Error updating automation: {e}")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    @staticmethod
    async def delete(current_user: User, automation_id: str, db: AsyncSession):
        try:
            stmt = delete(Automation).where(
                Automation.id == automation_id, Automation.user_id == current_user.id
            )
            result = await db.execute(stmt)
            await db.commit()
            if result.rowcount == 0:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Automation not found",
                )
            return {"message": "Automation deleted successfully"}
        except HTTPException:
            raise
        except Exception as e:
            await db.rollback()
            logger.error(f"Error deleting automation: {e}")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    @staticmethod
    async def get_by_id(current_user: User, automation_id: str, db: AsyncSession):
        try:
            query = select(Automation).where(
                Automation.id == automation_id, Automation.user_id == current_user.id
            )
            result = await db.execute(query)
            automation = result.scalar_one_or_none()
            if not automation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Automation not found",
                )
            return automation
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting automation by id: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
            )

    @staticmethod
    async def get_multiple(
        current_user: User,
        skip: int = 0,
        limit: int = 100,
        db: AsyncSession = None,
    ):
        try:
            query = select(Automation).where(Automation.user_id == current_user.id)
            query = query.offset(skip).limit(limit)
            result = await db.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting multiple automations: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
            )


class AutomationBlockCRUD:
    @staticmethod
    async def create(
        current_user: User,
        block_data: AutomationBlockCreate,
        db: AsyncSession,
    ):
        try:
            # Verify automation belongs to user
            automation_query = select(Automation).where(
                Automation.id == block_data.automation_id,
                Automation.user_id == current_user.id,
            )
            automation_result = await db.execute(automation_query)
            automation = automation_result.scalar_one_or_none()

            if not automation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Automation not found"
                )

            new_block = AutomationBlock(**block_data.model_dump())
            db.add(new_block)
            await db.commit()
            await db.refresh(new_block)
            return new_block
        except HTTPException:
            raise
        except Exception as e:
            await db.rollback()
            logger.error(f"Error creating automation block: {e}")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    @staticmethod
    async def update(
        current_user: User,
        block_id: str,
        block_data: AutomationBlockUpdate,
        db: AsyncSession,
    ):
        try:
            # Verify block belongs to user's automation
            query = (
                select(AutomationBlock)
                .join(Automation)
                .where(
                    AutomationBlock.id == block_id,
                    Automation.user_id == current_user.id,
                )
            )
            result = await db.execute(query)
            block = result.scalar_one_or_none()

            if not block:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Automation block not found",
                )

            stmt = (
                update(AutomationBlock)
                .where(AutomationBlock.id == block_id)
                .values(**block_data.model_dump(exclude_unset=True))
                .returning(AutomationBlock)
            )
            result = await db.execute(stmt)
            await db.commit()
            return result.scalar_one()
        except HTTPException:
            raise
        except Exception as e:
            await db.rollback()
            logger.error(f"Error updating automation block: {e}")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    @staticmethod
    async def delete(current_user: User, block_id: str, db: AsyncSession):
        try:
            # Verify block belongs to user's automation
            query = (
                select(AutomationBlock)
                .join(Automation)
                .where(
                    AutomationBlock.id == block_id,
                    Automation.user_id == current_user.id,
                )
            )
            result = await db.execute(query)
            block = result.scalar_one_or_none()

            if not block:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Automation block not found",
                )

            stmt = delete(AutomationBlock).where(AutomationBlock.id == block_id)
            await db.execute(stmt)
            await db.commit()
            return {"message": "Automation block deleted successfully"}
        except HTTPException:
            raise
        except Exception as e:
            await db.rollback()
            logger.error(f"Error deleting automation block: {e}")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    @staticmethod
    async def get_by_id(current_user: User, block_id: str, db: AsyncSession):
        try:
            query = (
                select(AutomationBlock)
                .join(Automation)
                .where(
                    AutomationBlock.id == block_id,
                    Automation.user_id == current_user.id,
                )
            )
            result = await db.execute(query)
            block = result.scalar_one_or_none()

            if not block:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Automation block not found",
                )
            return block
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting automation block by id: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
            )

    @staticmethod
    async def get_multiple(
        current_user: User,
        automation_id: str,
        skip: int = 0,
        limit: int = 100,
        db: AsyncSession = None,
    ):
        try:
            # Verify automation belongs to user
            automation_query = select(Automation).where(
                Automation.id == automation_id, Automation.user_id == current_user.id
            )
            automation_result = await db.execute(automation_query)
            automation = automation_result.scalar_one_or_none()

            if not automation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Automation not found"
                )

            query = (
                select(AutomationBlock)
                .where(AutomationBlock.automation_id == automation_id)
                .offset(skip)
                .limit(limit)
            )
            result = await db.execute(query)
            return result.scalars().all()
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting multiple automation blocks: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
            )


class AutomationBlockConnectionCRUD:
    @staticmethod
    async def create(
        current_user: User,
        connection_data: AutomationBlockConnectionCreate,
        db: AsyncSession,
    ):
        try:
            # Verify both blocks belong to user's automation
            from_block_query = (
                select(AutomationBlock)
                .join(Automation)
                .where(
                    AutomationBlock.id == connection_data.from_block_id,
                    Automation.user_id == current_user.id,
                )
            )
            to_block_query = (
                select(AutomationBlock)
                .join(Automation)
                .where(
                    AutomationBlock.id == connection_data.to_block_id,
                    Automation.user_id == current_user.id,
                )
            )

            from_result = await db.execute(from_block_query)
            to_result = await db.execute(to_block_query)

            from_block = from_result.scalar_one_or_none()
            to_block = to_result.scalar_one_or_none()

            if not from_block or not to_block:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="One or both blocks not found",
                )

            # Check if connection already exists (prevent duplicates)
            existing_query = select(AutomationBlockConnection).where(
                AutomationBlockConnection.from_block_id
                == connection_data.from_block_id,
                AutomationBlockConnection.to_block_id == connection_data.to_block_id,
            )
            existing_result = await db.execute(existing_query)
            existing = existing_result.scalar_one_or_none()
            if existing:
                return existing

            new_connection = AutomationBlockConnection(**connection_data.model_dump())
            db.add(new_connection)
            await db.commit()
            await db.refresh(new_connection)
            return new_connection
        except HTTPException:
            raise
        except Exception as e:
            await db.rollback()
            logger.error(f"Error creating automation block connection: {e}")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    @staticmethod
    async def update(
        current_user: User,
        connection_id: str,
        connection_data: AutomationBlockConnectionUpdate,
        db: AsyncSession,
    ):
        try:
            # Verify connection belongs to user's automation
            query = (
                select(AutomationBlockConnection)
                .join(
                    AutomationBlock,
                    AutomationBlockConnection.from_block_id == AutomationBlock.id,
                )
                .join(Automation)
                .where(
                    AutomationBlockConnection.id == connection_id,
                    Automation.user_id == current_user.id,
                )
            )
            result = await db.execute(query)
            connection = result.scalar_one_or_none()

            if not connection:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Automation block connection not found",
                )

            stmt = (
                update(AutomationBlockConnection)
                .where(AutomationBlockConnection.id == connection_id)
                .values(**connection_data.model_dump(exclude_unset=True))
                .returning(AutomationBlockConnection)
            )
            result = await db.execute(stmt)
            await db.commit()
            return result.scalar_one()
        except HTTPException:
            raise
        except Exception as e:
            await db.rollback()
            logger.error(f"Error updating automation block connection: {e}")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    @staticmethod
    async def delete(current_user: User, connection_id: str, db: AsyncSession):
        try:
            # Verify connection belongs to user's automation
            query = (
                select(AutomationBlockConnection)
                .join(
                    AutomationBlock,
                    AutomationBlockConnection.from_block_id == AutomationBlock.id,
                )
                .join(Automation)
                .where(
                    AutomationBlockConnection.id == connection_id,
                    Automation.user_id == current_user.id,
                )
            )
            result = await db.execute(query)
            connection = result.scalar_one_or_none()

            if not connection:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Automation block connection not found",
                )

            stmt = delete(AutomationBlockConnection).where(
                AutomationBlockConnection.id == connection_id
            )
            await db.execute(stmt)
            await db.commit()
            return {"message": "Automation block connection deleted successfully"}
        except HTTPException:
            raise
        except Exception as e:
            await db.rollback()
            logger.error(f"Error deleting automation block connection: {e}")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    @staticmethod
    async def get_by_id(current_user: User, connection_id: str, db: AsyncSession):
        try:
            query = (
                select(AutomationBlockConnection)
                .join(
                    AutomationBlock,
                    AutomationBlockConnection.from_block_id == AutomationBlock.id,
                )
                .join(Automation)
                .where(
                    AutomationBlockConnection.id == connection_id,
                    Automation.user_id == current_user.id,
                )
            )
            result = await db.execute(query)
            connection = result.scalar_one_or_none()

            if not connection:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Automation block connection not found",
                )
            return connection
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting automation block connection by id: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
            )

    @staticmethod
    async def get_multiple(
        current_user: User,
        automation_id: str,
        skip: int = 0,
        limit: int = 100,
        db: AsyncSession = None,
    ):
        try:
            # Verify automation belongs to user
            automation_query = select(Automation).where(
                Automation.id == automation_id, Automation.user_id == current_user.id
            )
            automation_result = await db.execute(automation_query)
            automation = automation_result.scalar_one_or_none()

            if not automation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Automation not found"
                )

            query = (
                select(AutomationBlockConnection)
                .join(
                    AutomationBlock,
                    AutomationBlockConnection.from_block_id == AutomationBlock.id,
                )
                .where(AutomationBlock.automation_id == automation_id)
                .offset(skip)
                .limit(limit)
            )
            result = await db.execute(query)
            return result.scalars().all()
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting multiple automation block connections: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
            )


class AutomationExecutionCRUD:
    @staticmethod
    async def get_by_automation_id(
        current_user: User,
        automation_id: str,
        skip: int = 0,
        limit: int = 50,
        db: AsyncSession = None,
    ):
        try:
            # Verify automation belongs to user
            automation_query = select(Automation).where(
                Automation.id == automation_id, Automation.user_id == current_user.id
            )
            automation_result = await db.execute(automation_query)
            automation = automation_result.scalar_one_or_none()

            if not automation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Automation not found"
                )

            query = (
                select(AutomationExecution)
                .where(AutomationExecution.automation_id == automation_id)
                .order_by(AutomationExecution.started_at.desc())
                .offset(skip)
                .limit(limit)
            )
            result = await db.execute(query)
            return result.scalars().all()
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting automation executions: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
            )


class GalleryCRUD:
    @staticmethod
    async def get_images(
        current_user: User,
        skip: int = 0,
        limit: int = 20,
        db: AsyncSession = None,
    ):
        try:
            query = (
                select(AutomationBlockExecution)
                .join(
                    AutomationExecution,
                    AutomationBlockExecution.execution_id == AutomationExecution.id,
                )
                .where(AutomationExecution.user_id == current_user.id)
                .where(
                    or_(
                        AutomationBlockExecution.output_data["output_type"].as_string()
                        == "image_url",
                        AutomationBlockExecution.output_data["output_type"].as_string()
                        == "video_url",
                    )
                )
                .order_by(AutomationBlockExecution.started_at.desc())
                .offset(skip)
                .limit(limit)
            )
            result = await db.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting gallery images: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
            )


class AutomationBlockExecutionCRUD:
    @staticmethod
    async def get_by_execution_id(
        current_user: User,
        execution_id: str,
        db: AsyncSession = None,
    ):
        try:
            # Verify execution belongs to user
            execution_query = select(AutomationExecution).where(
                AutomationExecution.id == execution_id,
                AutomationExecution.user_id == current_user.id,
            )
            execution_result = await db.execute(execution_query)
            execution = execution_result.scalar_one_or_none()

            if not execution:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found"
                )

            query = (
                select(AutomationBlockExecution)
                .where(AutomationBlockExecution.execution_id == execution_id)
                .order_by(AutomationBlockExecution.started_at.asc())
            )
            result = await db.execute(query)
            return result.scalars().all()
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting block executions: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
            )
