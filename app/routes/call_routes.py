import logging
from fastapi import APIRouter, HTTPException, Depends, WebSocket
from app.models.api import (
    IncomingCallRequest, 
    SpeechInput, 
    SilenceRequest, 
    HangupRequest, 
    AIResponse
)
from app.services.conversation_handler import conversation_handler
from app.services.sarvam_stt import SarvamSTTClient
from app.services.twilio_config import twilio_manager
from app.services.twilio_stream_handler import TwilioStreamHandler
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/call", tags=["Call Handling"])

# Initializing STT client for routes
stt_client = SarvamSTTClient(api_key=settings.SARVAM_API_KEY)

@router.post(
    "/incoming",
    response_model=AIResponse,
    summary="Handle incoming call initialization",
    description="Initializes the AI session when a call is first received. Returns the initial system greeting.",
    tags=["Core Call Flow"]
)
async def handle_incoming_call_request(request: IncomingCallRequest):
    try:
        greeting_text = await conversation_handler.handle_twilio_call_start(
            call_sid=request.call_id,
            caller_phone=request.caller_phone
        )
        return AIResponse(
            call_id=request.call_id,
            text_response=greeting_text,
            state="GREETING"
        )
    except Exception as e:
        logger.error(f"Error handling incoming call: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal Server Error")

@router.post(
    "/speech",
    response_model=AIResponse,
    summary="Process transcribed user speech",
    description="Main endpoint for processing user logic after STT. Updates conversation state and returns AI response.",
    tags=["Core Call Flow"]
)
async def process_speech(request: SpeechInput):
    try:
        transcript = request.audio_stream # Using audio_stream field as transcript for this generic route
        if not transcript:
            return await conversation_handler.process_user_speech(request.call_id, "")

        response = await conversation_handler.process_user_speech(
            call_sid=request.call_id,
            transcript=transcript
        )
        return response
    except Exception as e:
        logger.error(f"Error processing speech: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal Server Error")

# initiate_call removed (merged into /incoming)

@router.post("/silence", response_model=AIResponse)
async def handle_silence_request(request: SilenceRequest):
    """
    Handle silence detection during the call.
    """
    try:
        response = await conversation_handler.handle_silence(
            call_sid=request.call_id,
            duration=request.duration
        )
        if not response:
            return AIResponse(call_id=request.call_id, text_response="", state="WAITING")
        return response
    except Exception as e:
        logger.error(f"Error handling silence: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal Server Error")

@router.post("/hangup")
async def handle_hangup_cleanup(request: HangupRequest):
    """
    Cleanup on call termination (generic).
    """
    try:
        await conversation_handler.handle_hangup(call_sid=request.call_id)
        return {"status": "success", "message": "Session destroyed"}
    except Exception as e:
        logger.warning(f"Error during hangup cleanup: {str(e)}")
        return {"status": "partial_success", "message": "Cleanup attempted"}

@router.post("/outbound")
async def initiate_outbound_call(to_number: str):
    """
    Initiate an outbound call via Twilio for testing or follow-ups.
    """
    call_sid = twilio_manager.make_call(to_number)
    if not call_sid:
        raise HTTPException(status_code=500, detail="Failed to initiate call")
    return {"call_sid": call_sid, "status": "initiated"}

@router.get("/status/{call_sid}")
async def get_call_status(call_sid: str):
    """
    Retrieve real-time status of a call from Twilio.
    """
    status = twilio_manager.get_call_status(call_sid)
    if not status:
        raise HTTPException(status_code=404, detail="Call not found")
    return {"call_sid": call_sid, "status": status}

@router.post("/hangup/{call_sid}")
async def terminate_call(call_sid: str):
    """
    Programmatically end an active Twilio call.
    """
    success = twilio_manager.end_call(call_sid)
    await conversation_handler.handle_hangup(call_sid)
    if not success:
        return {"status": "partial_success", "message": "Session destroyed, but Twilio hangup might have failed or call already ended"}
    return {"status": "success", "message": "Call terminated and session cleared"}

@router.websocket("/ws/call/{call_sid}")
async def handle_call_media_stream(websocket: WebSocket, call_sid: str):
    """
    WebSocket endpoint for real-time media streaming from Twilio.
    Identified by Call SID.
    """
    handler = TwilioStreamHandler(websocket)
    # The handler will extract call_sid from the 'start' event, 
    # but we can pass it if we want to bind it strictly.
    await handler.handle_stream()
