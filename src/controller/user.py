from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Security, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.crud.auth import AuthCRUD
from src.crud.user import UserCRUD

from src.models.sqlmodels.user import User
from src.models.dependency import get_session


class UserController:
    tags = ["user"]
    router = APIRouter(tags=tags)

    @staticmethod
    @router.post("/create/", response_model=User, status_code=status.HTTP_200_OK)
    async def create_user(
        username: str = Form(...),
        email: str = Form(...),
        name: str = Form(...),
        surname: str = Form(...),
        birth_date: str = Form(...),
        password: str = Form(...),
        profile_picture: UploadFile | None = File(default=None),
        db: AsyncSession = Depends(get_session),
    ):
        return await UserCRUD.create(
            username, email, name, surname, birth_date, password, profile_picture, db
        )

    @staticmethod
    @router.get("/user/{user_id}", response_model=User, status_code=status.HTTP_200_OK)
    async def get_user(user_id: str, db: AsyncSession = Depends(get_session)):
        return await UserCRUD.get_by_id(user_id, db)



    @staticmethod
    @router.get("/me/", response_model=User, status_code=status.HTTP_200_OK)
    async def read_user_me(
        current_user: Annotated[
            User,
            Security(
                AuthCRUD.get_current_user_with_access(),
            ),
        ],
        db: AsyncSession = Depends(get_session),
    ):
        return await UserCRUD.get_me(current_user, db)

