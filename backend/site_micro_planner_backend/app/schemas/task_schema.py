from pydantic import BaseModel
from datetime import datetime

class TaskBase(BaseModel):
    name: str
    description: str
    start_date: datetime
    end_date: datetime
    priority: int

class TaskCreate(TaskBase):
    pass

class Task(TaskBase):
    id: int

    class Config:
        orm_mode = True