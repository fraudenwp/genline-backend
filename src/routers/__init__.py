from src.controller.auth import AuthController
from src.controller.automation import AutomationController
from src.controller.user import UserController
from src.routers.router import Router

auth_route = Router(router=AuthController.router, prefix="/auth")
user_route = Router(router=UserController.router, prefix="/user")
automation_route = Router(router=AutomationController.router, prefix="/automation")

__all__ = [
    "auth_route",
    "user_route",
    "automation_route",
]
