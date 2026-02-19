import logging
from typing import Dict, List, Optional
from app.models.session import Session
from app.config import settings

logger = logging.getLogger(__name__)

class StateMachine:
    # State Constants
    GREETING = "GREETING"
    INTENT_CAPTURE = "INTENT_CAPTURE"
    BOOKING = "BOOKING"
    RESCHEDULE = "RESCHEDULE"
    CANCEL = "CANCEL"
    COLLECT_INFORMATION = "COLLECT_INFORMATION"
    FINAL_CONFIRM = "FINAL_CONFIRM"
    SUCCESS = "SUCCESS"
    CLOSING = "CLOSING"
    CLARIFICATION = "CLARIFICATION"
    RESET = "RESET"
    END = "END"

    # Valid transitions dictionary
    VALID_TRANSITIONS = {
        GREETING: [INTENT_CAPTURE],
        INTENT_CAPTURE: [BOOKING, RESCHEDULE, CANCEL, CLARIFICATION, RESET],
        BOOKING: [COLLECT_INFORMATION],
        RESCHEDULE: [COLLECT_INFORMATION],
        CANCEL: [COLLECT_INFORMATION],
        COLLECT_INFORMATION: [FINAL_CONFIRM, CLARIFICATION],
        FINAL_CONFIRM: [SUCCESS, COLLECT_INFORMATION, INTENT_CAPTURE], # COLLECT_INF is for 'retry' logic
        SUCCESS: [CLOSING, INTENT_CAPTURE],
        CLARIFICATION: [INTENT_CAPTURE, RESET],
        RESET: [INTENT_CAPTURE],
        CLOSING: [END],
        END: []
    }

    def __init__(self, session: Session):
        self.session = session

    def transition(self, new_state: str, context: Optional[str] = None) -> bool:
        """
        Transition the session to a new state if the transition is valid.
        """
        current_state = self.session.state
        if self._is_valid_transition(current_state, new_state):
            logger.info(f"Transitioning session {self.session.call_id} from {current_state} to {new_state}")
            self.session.state = new_state
            if context:
                self.session.add_message("system", f"State transitioned to {new_state}. Context: {context}")
            return True
        else:
            logger.warning(f"Invalid transition attempted: {current_state} -> {new_state}")
            return False

    def _is_valid_transition(self, from_state: str, to_state: str) -> bool:
        """
        Validate state transition rules.
        """
        return to_state in self.VALID_TRANSITIONS.get(from_state, [])

    def get_current_state(self) -> str:
        """
        Return the current state of the session.
        """
        return self.session.state

    def get_next_prompt(self) -> str:
        """
        Get appropriate prompt for the current state using ResponseGenerator.
        """
        from app.utils.response_generator import response_generator
        
        state = self.session.state
        slots = self.session.slots
        intent = self.session.intent

        if state == self.GREETING:
            return response_generator.generate_greeting()

        elif state == self.INTENT_CAPTURE:
            return response_generator.generate_reset_prompt()

        elif state == self.COLLECT_INFORMATION:
            # Deterministic missing slot logic
            missing_slot = None
            if intent == "BOOK_APPOINTMENT":
                for slot in ["patient_name", "phone", "specialization", "date", "time"]:
                    if not getattr(slots, slot):
                        missing_slot = slot
                        break
            elif intent == "RESCHEDULE_APPOINTMENT":
                for slot in ["phone", "appointment_id", "date", "time"]:
                    if not getattr(slots, slot):
                        missing_slot = slot
                        break
            elif intent == "CANCEL_APPOINTMENT":
                for slot in ["phone", "appointment_id"]:
                    if not getattr(slots, slot):
                        missing_slot = slot
                        break

            if missing_slot:
                return response_generator.generate_slot_question(missing_slot, intent)

        elif state == self.FINAL_CONFIRM:
            details = slots.model_dump()
            details["intent"] = intent
            # In a real app, we'd resolve doctor_id to name here
            details["doctor_name"] = slots.specialization or "the specialist"
            return response_generator.generate_confirmation(details)

        elif state == self.SUCCESS:
            return response_generator.generate_success_message(intent, slots.appointment_id)

        elif state == self.CLARIFICATION:
            return response_generator.generate_clarification_request(self.session.clarification_count)

        elif state == self.RESET or state == self.INTENT_CAPTURE:
            return response_generator.generate_reset_prompt()

        elif state == self.CLOSING:
            return response_generator.generate_closing()

        return "How can I help you today?"

