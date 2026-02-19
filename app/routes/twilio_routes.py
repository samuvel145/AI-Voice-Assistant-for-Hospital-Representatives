from fastapi import APIRouter, Request, Response, WebSocket, WebSocketDisconnect
from app.utils.twiml_helpers import twiml_helper
from app.services.conversation_handler import conversation_handler
from app.services.twilio_config import twilio_manager
from app.utils.logging_config import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/twilio", tags=["Twilio Webhooks"])

from app.config import settings

@router.post(
    "/voice",
    summary="Initial call webhook",
    description="Handles incoming Twilio calls. If recording is enabled, requests consent first.",
    responses={200: {"description": "TwiML XML response"}}
)
async def handle_twilio_voice(request: Request):
    from app.services.session_manager import session_manager
    
    # Simple Rate Limiting
    if len(session_manager.sessions) >= settings.MAX_CONCURRENT_CALLS_PER_POD:
        logger.warning("Call rejected: Capacity reached")
        twiml = twiml_helper.generate_busy_twiml()
        return Response(content=twiml, media_type="application/xml")

    if settings.ENABLE_CALL_RECORDING:
        # Request consent before proceeding to greeting
        twiml = twiml_helper.generate_consent_twiml(action_url="/twilio/voice-final")
        return Response(content=twiml, media_type="application/xml")

    # If recording is disabled, proceed directly to voice-final logic (greeting)
    return await handle_twilio_voice_final(request)

@router.post("/voice-final")
async def handle_twilio_voice_final(request: Request):
    """Handles the final handshake after consent (or directly if disabled)."""
    from app.services.session_manager import session_manager
    from app.services.conversation_handler import conversation_handler
    
    form_data = await request.form()
    call_sid = form_data.get("CallSid")
    phone_number = form_data.get("From")
    speech_result = form_data.get("SpeechResult", "").lower()

    # Determine consent
    consent_given = "yes" in speech_result or "agree" in speech_result or "consent" in speech_result
    if not settings.ENABLE_CALL_RECORDING:
        consent_given = False

    logger.info(f"Call {call_sid}: Recording consent = {consent_given}")
    
    # Initialize session
    greeting_text = await conversation_handler.handle_twilio_call_start(
        call_sid=call_sid,
        caller_phone=phone_number
    )
    
    # Store consent in session (via SessionManager)
    await session_manager.update_session(call_sid, recording_consent=consent_given)
    
    # Generate TwiML with optional recording
    twiml = twiml_helper.generate_greeting_twiml(
        greeting_text=greeting_text,
        stream_url=twilio_manager.websocket_url,
        status_callback_url=twilio_manager.status_callback_url,
        start_recording=consent_given
    )
    
    return Response(content=twiml, media_type="application/xml")

@router.websocket("/stream")
async def handle_media_stream(websocket: WebSocket):
    """
    **Twilio WebSocket Media Stream**
    
    Real-time bi-directional audio streaming.
    - Twilio sends mu-law audio chunks.
    - AI processes chunks and sends responses back.
    - Managed by `TwilioStreamHandler`.
    """
    from app.services.twilio_stream_handler import TwilioStreamHandler
    handler = TwilioStreamHandler(websocket)
    await handler.handle_stream()

@router.post(
    "/status",
    summary="Twilio Status Callback",
    description="Endpoint for Twilio to report call status changes (ringing, completed, failed).",
    tags=["Twilio Webhooks"]
)
async def handle_call_status(request: Request):
    form_data = await request.form()
    call_sid = form_data.get("CallSid")
    status = form_data.get("CallStatus")
    
    logger.info(f"Twilio Call {call_sid} status update: {status}")
    
    # Use the dedicated end-of-call handler
    if status in ["completed", "failed", "no-answer", "busy"]:
        await conversation_handler.handle_twilio_call_end(call_sid, status)
        
    return Response(status_code=200)

@router.post("/recording-callback")
async def handle_recording_callback(request: Request):
    """Handles Twilio recording status callbacks."""
    from app.services.call_recording import recording_service
    form_data = await request.form()
    call_sid = form_data.get("CallSid")
    recording_url = form_data.get("RecordingUrl")
    
    if recording_url:
        recording_service.track_recording(call_sid, recording_url)
        
    return Response(status_code=200)

@router.post(
    "/gather",
    summary="Twilio Gather Webhook",
    description="Fallback webhook for processing user input captured via TwiML <Gather>.",
    tags=["Twilio Webhooks"]
)
async def handle_twilio_gather(request: Request):
    form_data = await request.form()
    call_sid = form_data.get("CallSid")
    transcript = form_data.get("SpeechResult")
    
    logger.info(f"Gathered speech for {call_sid}: {transcript}")
    
    ai_response = await conversation_handler.process_user_speech(call_sid=call_sid, transcript=transcript)

    
    # Generate response TwiML using helper
    if ai_response.should_end_call:
        twiml = twiml_helper.generate_response_twiml(ai_response.text_response, should_end_call=True)
    else:
        # If not ending, we might want to Gather again in the fallback flow
        twiml = twiml_helper.generate_gather_twiml(ai_response.text_response, action_url="/twilio/gather")
        
    return Response(content=twiml, media_type="application/xml")

