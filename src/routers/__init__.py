from src.controller.automation import AutomationController
from src.controller.user import UserController
from src.routers.router import Router


user_route = Router(router=UserController.router, prefix="/user")
automation_route = Router(router=AutomationController.router, prefix="/automation")

__all__ = [
    "user_route",
    "automation_route",
]
