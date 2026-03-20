from pydantic import BaseModel

class FeedbackBase(BaseModel):
    task_id: int
    feedback_text: str
    rating: float

class FeedbackCreate(FeedbackBase):
    pass

class Feedback(FeedbackBase):
    id: int

    class Config:
        orm_mode = True