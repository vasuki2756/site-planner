from pydantic import BaseModel

class PlanningRequest(BaseModel):
    task_ids: list[int]

class PlanningResponse(BaseModel):
    plan: dict