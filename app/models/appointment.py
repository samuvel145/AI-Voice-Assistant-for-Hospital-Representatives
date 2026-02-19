from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum

class AppointmentStatus(str, Enum):
    CONFIRMED = "confirmed"
    RESCHEDULED = "rescheduled"
    CANCELED = "canceled"
    COMPLETED = "completed"

class Appointment(BaseModel):
    id: str
    patient_name: str
    phone: str
    doctor_id: str
    doctor_name: str
    specialization: str
    date: str  # Format: YYYY-MM-DD
    time: str  # Format: HH:MM
    status: AppointmentStatus = AppointmentStatus.CONFIRMED
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    canceled_at: Optional[datetime] = None
