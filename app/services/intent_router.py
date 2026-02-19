import logging
from typing import Dict, Any, Optional
from app.services.session_manager import session_manager, SessionManager
from app.services.appointment_service import appointment_service, AppointmentService
from app.services.data_manager import data_manager, DataManager
from app.services.state_machine import StateMachine
from app.models.session import Session
from app.utils.mock_data import get_out_of_scope_responses

logger = logging.getLogger(__name__)

class IntentRouter:
    """
    Routes intents to appropriate handlers and manages slot filling.
    """
    def __init__(
        self, 
        session_mgr: SessionManager = session_manager, 
        appt_service: AppointmentService = appointment_service,
        data_mgr: DataManager = data_manager
    ):
        self.session_manager = session_mgr
        self.appointment_service = appt_service
        self.data_manager = data_mgr

    async def route(self, call_id: str, intent: str, entities: Dict[str, Any]) -> str:
        """
        Route to the appropriate handler based on intent and return the next response text.
        """
        session = await self.session_manager.get_session(call_id)
        if not session:
            logger.error(f"Session not found for routing: {call_id}")
            return "I apologize, but I lost our connection. How can I help you?"

        # Initialize state machine for this session
        sm = StateMachine(session)
        
        # 1. Update session intent if provided
        if intent and intent != "UNCLEAR":
            session.intent = intent
            # Transition to appropriate top-level state if we were still in capture mode
            if session.state in [StateMachine.INTENT_CAPTURE, StateMachine.GREETING]:
                target_state = intent.replace("_APPOINTMENT", "") # e.g., BOOK_APPOINTMENT -> BOOKING
                sm.transition(target_state)

        # 2. Update slots with extracted entities
        self._update_slots(session, entities)

        # 3. Route to specific handler logic
        handlers = {
            "BOOK_APPOINTMENT": self._handle_booking,
            "RESCHEDULE_APPOINTMENT": self._handle_rescheduling,
            "CANCEL_APPOINTMENT": self._handle_cancellation,
            "OUT_OF_SCOPE": self._handle_out_of_scope,
            "UNCLEAR": self._handle_unclear
        }

        handler = handlers.get(session.intent, self._handle_unclear)
        return await handler(session, entities, sm)

    async def _handle_booking(self, session: Session, entities: Dict[str, Any], sm: StateMachine) -> str:
        """Handler for new appointment booking flow"""
        # If slots are complete, transition to FINAL_CONFIRM
        if session.slots.is_complete("BOOK_APPOINTMENT"):
            sm.transition(StateMachine.FINAL_CONFIRM)
        else:
            sm.transition(StateMachine.COLLECT_INFORMATION)
            
        return sm.get_next_prompt()

    async def _handle_rescheduling(self, session: Session, entities: Dict[str, Any], sm: StateMachine) -> str:
        """Handler for rescheduling flow"""
        if session.slots.is_complete("RESCHEDULE_APPOINTMENT"):
            sm.transition(StateMachine.FINAL_CONFIRM)
        else:
            sm.transition(StateMachine.COLLECT_INFORMATION)
            
        return sm.get_next_prompt()

    async def _handle_cancellation(self, session: Session, entities: Dict[str, Any], sm: StateMachine) -> str:
        """Handler for cancellation flow"""
        if session.slots.is_complete("CANCEL_APPOINTMENT"):
            sm.transition(StateMachine.FINAL_CONFIRM)
        else:
            sm.transition(StateMachine.COLLECT_INFORMATION)
            
        return sm.get_next_prompt()

    async def _handle_out_of_scope(self, session: Session, entities: Dict[str, Any], sm: StateMachine) -> str:
        """Handler for off-topic questions"""
        responses = get_out_of_scope_responses()
        
        # Simple keyword matching from entities or context to pick specific out-of-scope response
        query_type = "fees" # Default
        for key in responses.keys():
            if key in str(entities).lower() or key in session.context[-1]["content"].lower():
                query_type = key
                break
                
        return responses[query_type]

    async def _handle_unclear(self, session: Session, entities: Dict[str, Any], sm: StateMachine) -> str:
        """Handler for unclear intent/speech"""
        session.clarification_count += 1
        
        if session.clarification_count >= 2: # Limit from PRD/config
            sm.transition(StateMachine.RESET)
        else:
            sm.transition(StateMachine.CLARIFICATION)
            
        return sm.get_next_prompt()

    def _update_slots(self, session: Session, entities: Dict[str, Any]):
        """Fill conversation slots from extracted entities"""
        slots = session.slots
        
        if "person_name" in entities:
            slots.patient_name = entities["person_name"]
        if "phone_number" in entities:
            slots.phone = entities["phone_number"]
        if "medical_specialization" in entities:
            slots.specialization = entities["medical_specialization"]
        if "doctor_name" in entities:
            # We would theoretically look up doctor_id here
            slots.doctor_id = "DOC001" # Mock
        if "date" in entities:
            slots.date = entities["date"]
        if "time" in entities:
            slots.time = entities["time"]
        if "appointment_id" in entities:
            slots.appointment_id = entities["appointment_id"]
        if "confirmation" in entities:
            slots.confirmation = entities["confirmation"]

    async def _generate_next_question(self, session: Session) -> str:
        """Utility to get next prompt based on state machine"""
        sm = StateMachine(session)
        return sm.get_next_prompt()

# Singleton instance
intent_router = IntentRouter()
