import logging
from typing import Dict, Any, Optional, List
from app.config import settings

logger = logging.getLogger(__name__)

class ResponseGenerator:
    """
    Centralized utility for generating professional and friendly natural language responses.
    """
    
    @staticmethod
    def generate_greeting() -> str:
        """Return a warm, professional hospital greeting."""
        return f"Hello! This is {settings.ASSISTANT_NAME} from {settings.HOSPITAL_NAME}. How may I help you today?"

    @staticmethod
    def generate_slot_question(missing_slot: str, intent: str) -> str:
        """Generate a natural question for a missing piece of information."""
        questions = {
            "patient_name": "I'd be happy to help you with that. May I have your name, please?",
            "phone": "Thank you. And what is your 10-digit phone number so I can manage your appointment?",
            "specialization": "Which department would you like to visit? We have cardiologists, dermatologists, orthopedic surgeons, pediatricians, and general physicians.",
            "date": "When would you like to schedule your visit?",
            "time": "What time works best for you? We have slots available throughout the day.",
            "appointment_id": "I found your record. Could you please specify which appointment you'd like to update?",
        }
        
        # Override questions based on context if necessary
        if intent == "RESCHEDULE_APPOINTMENT" and missing_slot == "phone":
            return "I can help you reschedule. May I have your phone number to look up your existing appointment?"
        elif intent == "CANCEL_APPOINTMENT" and missing_slot == "phone":
            return "I understand you'd like to cancel. Could I have your phone number to find your booking?"

        return questions.get(missing_slot, "Could you please provide more details?")

    @staticmethod
    def generate_confirmation(details: Dict[str, Any]) -> str:
        """Generate a summary for final user confirmation."""
        intent = details.get("intent", "action")
        name = details.get("patient_name", "the patient")
        doctor = details.get("doctor_name", "the doctor")
        date = details.get("date", "the requested date")
        time = details.get("time", "the requested time")
        
        if intent == "BOOK_APPOINTMENT":
            return (f"Let me confirm those details. I'm booking an appointment for {name} "
                    f"with {doctor} on {date} at {time}. Is that correct?")
        elif intent == "RESCHEDULE_APPOINTMENT":
            return (f"I'm rescheduling your appointment with {doctor} to {date} at {time}. "
                    f"Should I proceed with this change?")
        elif intent == "CANCEL_APPOINTMENT":
            return (f"I'm ready to cancel your appointment with {doctor} for {date} at {time}. "
                    f"Are you sure you want to cancel?")
        
        return "I have all the details. Should I proceed?"

    @staticmethod
    def generate_success_message(intent: str, appt_id: Optional[str] = None) -> str:
        """Generate a success confirmation message."""
        base = "Perfect! "
        if intent == "BOOK_APPOINTMENT":
            msg = f"Your appointment has been successfully booked. Your appointment ID is {appt_id}. "
        elif intent == "RESCHEDULE_APPOINTMENT":
            msg = "Your appointment has been successfully rescheduled. "
        elif intent == "CANCEL_APPOINTMENT":
            msg = "Your appointment has been canceled successfully. "
        else:
            msg = "Action completed. "
            
        return base + msg + "Is there anything else I can help you with?"

    @staticmethod
    def generate_clarification_request(attempt: int = 1) -> str:
        """Generate progressive clarification prompts."""
        if attempt == 1:
            return "I'm sorry, I didn't quite catch that. Could you please repeat what you'd like to do?"
        return ("I'm still having a little trouble understanding. Let me help you with some options. "
                "Would you like to book a new appointment, reschedule an existing one, or cancel one?")

    @staticmethod
    def generate_reset_prompt() -> str:
        """Generate an explicit reset prompt presenting simple options."""
        return ("I apologize, but I'm having difficulty understanding your request. "
                "To help you best, I can assist with three things: booking a new appointment, "
                "rescheduling an existing one, or canceling an appointment. Which would you like to do?")

    @staticmethod
    def generate_out_of_scope_response(topic: str, custom_response: str) -> str:
        """Wrap an out-of-scope answer with a helpful redirection."""
        return f"{custom_response}"

    @staticmethod
    def generate_error_message(error_type: str) -> str:
        """Generate user-friendly error messages."""
        errors = {
            "SLOT_UNAVAILABLE": "I'm sorry, that specific time slot is no longer available. Would you like to try another time or a different date?",
            "APPOINTMENT_NOT_FOUND": "I couldn't find an existing appointment with those details. Let me double-check the phone number.",
            "PHONE_MISMATCH": "It looks like the phone number provided doesn't match our records for that appointment. Could you please re-verify your number?",
            "DOCTOR_NOT_FOUND": "I couldn't find the doctor you mentioned. Would you like me to list the available specialties again?",
            "DEFAULT": "I encountered a small hiccup on my end. Let's try that last step again."
        }
        return errors.get(error_type, errors["DEFAULT"])

    @staticmethod
    def generate_closing() -> str:
        """Return a friendly professional closing."""
        return f"Thank you for calling {settings.HOSPITAL_NAME}. Have a wonderful day and take care. Goodbye!"

# Create a default instance
response_generator = ResponseGenerator()
