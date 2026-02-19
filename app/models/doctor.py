from typing import List, Optional
from pydantic import BaseModel, Field

class WorkingHours(BaseModel):
    start: str = Field(..., description="Start time (e.g., 08:00)")
    end: str = Field(..., description="End time (e.g., 17:00)")
    lunch_break: Optional[str] = Field(None, description="Lunch break time (e.g., 13:00-14:00)")

class Doctor(BaseModel):
    id: str
    name: str
    specialization: str
    display_specialization: str
    working_hours: WorkingHours
    slot_duration_minutes: int = 30
    available_days: List[str] = Field(default_factory=lambda: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
