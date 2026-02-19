from typing import Optional
from pydantic import BaseModel, Field

class ConversationSlots(BaseModel):
    """
    Tracks entity extraction throughout the conversation.
    """
    patient_name: Optional[str] = None
    phone: Optional[str] = None
    specialization: Optional[str] = None
    doctor_id: Optional[str] = None
    appointment_id: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    confirmation: Optional[bool] = None

    def is_complete(self, intent_type: str) -> bool:
        """
        Check if all required slots for a specific intent are filled.
        """
        if intent_type == "BOOK_APPOINTMENT":
            return all([
                self.patient_name,
                self.phone,
                self.specialization,
                self.date,
                self.time
            ])
        elif intent_type == "RESCHEDULE_APPOINTMENT":
            return all([
                self.phone,
                self.appointment_id,
                self.date,
                self.time
            ])
        elif intent_type == "CANCEL_APPOINTMENT":
            return all([
                self.phone,
                self.appointment_id
            ])
        return False

    def clear(self):
        """Reset all slots"""
        for field in self.model_fields:
            setattr(self, field, None)
