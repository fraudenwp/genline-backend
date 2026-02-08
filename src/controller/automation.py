
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Security, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.crud.auth import AuthCRUD
from src.crud.user import UserCRUD
from src.models.dependency import get_session
class AutomationController:
    tags = ["automation"]
    router = APIRouter(tags=tags)
