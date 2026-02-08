from sqlmodel import SQLModel

class AutomationBase(SQLModel):
    pass

class Automation(AutomationBase, table=True):
    pass