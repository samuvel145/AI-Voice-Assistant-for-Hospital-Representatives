from app.utils.logging_config import get_logger
import asyncio
from typing import Dict, Any, Optional
from app.services.session_manager import session_manager
from app.services.sarvam_conversation import SarvamConversationClient
from app.services.sarvam_tts import SarvamTTSClient
from app.services.sarvam_stt import SarvamSTTClient
from app.services.intent_router import intent_router
from app.services.state_machine import StateMachine
from app.models.api import AIResponse
from app.config import settings

logger = get_logger(__name__)

class ConversationHandler:
    """
    Master orchestrator for the AI hospital assistant conversation.
    Ties together NLU, State Machine, and Business Logic.
    Enhanced for real-time streaming, Twilio integration, and structured logging.
    """
    def __init__(self):
        # Initializing clients with config
        self.stt_client = SarvamSTTClient(api_key=settings.SARVAM_API_KEY)
        self.conversation_client = SarvamConversationClient(api_key=settings.SARVAM_API_KEY)
        self.tts_client = SarvamTTSClient(api_key=settings.SARVAM_API_KEY, voice_id=settings.VOICE_ID)
        self.logger = logger.bind() # Base logger
        
        # Real-time state management
        # call_sid -> {partial_transcript: str, is_ai_speaking: bool, last_utterance_time: float}
        self.streams: Dict[str, Dict[str, Any]] = {}

    async def handle_twilio_call_start(self, call_sid: str, caller_phone: str) -> str:
        """
        Initialize session for a Twilio call and generate initial greeting text.
        """
        logger.info(f"Twilio call started: {call_sid} from {caller_phone}")
        
        # 1. Create session
        session = await session_manager.create_session(call_sid, caller_phone)
        
        # 2. Initialize stream state
        self.streams[call_sid] = {
            "partial_transcript": "",
            "is_ai_speaking": True, # Starting with greeting
            "last_utterance_time": 0.0
        }

        # 3. Get greeting from State Machine
        sm = StateMachine(session)
        greeting_text = sm.get_next_prompt()
        
        # 4. Update session history
        session.add_message("assistant", greeting_text)
        
        return greeting_text

    async def process_stream_transcript(self, call_sid: str, transcript: str, is_final: bool) -> Optional[str]:
        """
        Real-time processing of transcripts from Twilio Media Streams.
        Handles partial results, sentence boundaries, and interruptions.
        """
        if not transcript:
            return None

        # Get or initialize stream state
        if call_sid not in self.streams:
            self.streams[call_sid] = {"partial_transcript": "", "is_ai_speaking": False}
        
        state = self.streams[call_sid]

        # 1. Handle Interruption
        if state.get("is_ai_speaking"):
            logger.info(f"Interruption detected on {call_sid}. User said: {transcript}")
            state["is_ai_speaking"] = False
            # In a real system, we'd send a 'clear' event to Twilio here
            # For now, we'll just log and proceed to process the input

        if not is_final:
            # Buffer partial results
            state["partial_transcript"] = transcript
            logger.debug(f"Partial transcript for {call_sid}: {transcript}")
            return None

        # 2. Utterance is final (Sentence boundary detected)
        full_utterance = transcript
        state["partial_transcript"] = "" # Reset buffer
        logger.info(f"Final utterance for {call_sid}: {full_utterance}")

        # 3. Process utterance through existing AI logic
        response = await self.process_user_speech(call_sid, full_utterance)
        
        # 4. Mark that AI is now speaking
        state["is_ai_speaking"] = True
        
        return response.text_response

    async def process_user_speech(self, call_sid: str, transcript: str) -> AIResponse:
        """
        Process user utterance, update state, and generate next response.
        Works for both synchronous API and streaming fallback.
        """
        logger.info(f"Processing speech for {call_sid}: {transcript}")
        
        # 1. Retrieve session
        session = await session_manager.get_session(call_sid)
        if not session:
            logger.error(f"Session {call_sid} not found for speech processing")
            return AIResponse(
                call_id=call_sid, 
                text_response="I'm sorry, I seem to have lost our connection. Can you hear me?", 
                state="UNKNOWN",
                should_end_call=True
            )

        # Update last activity
        session.update_activity()
        session.add_message("user", transcript)

        # 2. Extract Intent and Entities
        intent_info = await self.conversation_client.infer_intent(transcript, session.context)
        entities = await self.conversation_client.extract_entities(transcript)
        
        # 3. Route to IntentRouter
        response_text = await intent_router.route(
            call_id=call_sid,
            intent=intent_info.get("intent"),
            entities=entities
        )

        # 4. Synthesize response to audio (stored in session context or returned)
        should_end = session.state == StateMachine.END
        
        if session.state == StateMachine.SUCCESS:
            ssml = self.tts_client.create_booking_confirmation_ssml(
                patient_name=session.slots.patient_name or "there",
                doctor_name=session.slots.doctor_id or "the doctor",
                date=session.slots.date or "tomorrow",
                time=session.slots.time or "soon"
            )
            tts_result = await self.tts_client.synthesize_ssml(ssml)
        else:
            tts_result = await self.tts_client.synthesize(response_text)

        # 5. Update session history
        session.add_message("assistant", response_text)

        return AIResponse(
            call_id=call_sid,
            text_response=response_text,
            audio_response=tts_result.get("audio_content"),
            should_end_call=should_end,
            state=session.state
        )

    async def handle_twilio_call_end(self, call_sid: str, call_status: str):
        """
        Handle the end of a Twilio call. Performs cleanup and logging.
        """
        logger.info(f"Twilio call ended: {call_sid} with status: {call_status}")
        
        if call_status not in ["completed", "failed", "no-answer"]:
            logger.warning(f"Unexpected end of call {call_sid}: {call_status}")

        # Cleanup stream state
        if call_sid in self.streams:
            del self.streams[call_sid]

        # Cleanup session
        await self.handle_hangup(call_sid)

    async def handle_silence(self, call_sid: str, duration: float) -> Optional[AIResponse]:
        """
        Handle silence detection. If duration exceeds limit, end call gracefully.
        """
        session = await session_manager.get_session(call_sid)
        if not session:
            return None

        silence_limit = settings.SILENCE_TIMEOUT_SECONDS
        
        if duration >= silence_limit:
            logger.info(f"Silence timeout reached for {call_sid}: {duration}s")
            
            sm = StateMachine(session)
            sm.transition(StateMachine.CLOSING)
            closing_text = sm.get_next_prompt()
            
            tts_result = await self.tts_client.synthesize(closing_text)
            sm.transition(StateMachine.END)
            
            return AIResponse(
                call_id=call_sid,
                text_response=closing_text,
                audio_response=tts_result.get("audio_content"),
                should_end_call=True,
                state=session.state
            )
            
        return None

    async def handle_hangup(self, call_sid: str):
        """
        Perform cleanup when a call is terminated.
        """
        logger.info(f"Cleanup for hung-up call: {call_sid}")
        await session_manager.destroy_session(call_sid)

# Singleton instance
conversation_handler = ConversationHandler()


# Singleton instance
conversation_handler = ConversationHandler()
