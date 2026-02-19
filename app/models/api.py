from typing import Optional, List, Any
from pydantic import BaseModel, Field

# --- Request Models ---

class IncomingCallRequest(BaseModel):
    """Initial request model when a call is initiated via API"""
    call_id: str = Field(..., description="Unique Twilio CallSid", example="CA1234567890abcdef")
    caller_phone: str = Field(..., description="The phone number of the caller", example="+15550109999")

class SpeechInput(BaseModel):
    """Streaming speech input model for real-time processing"""
    call_id: str = Field(..., description="Active session ID", example="CA1234567890abcdef")
    audio_stream: str = Field(..., description="Base64 encoded mu-law audio chunk", example="...base64data...")
    is_final: bool = Field(False, description="Flag indicating end of user utterance")

class SilenceRequest(BaseModel):
    """Request model for handling silence detection events"""
    call_id: str = Field(..., description="Active session ID", example="CA1234567890abcdef")
    duration: float = Field(..., description="Silence duration in seconds", example=15.0)

class HangupRequest(BaseModel):
    """Request model for handling manual or automated hangup"""
    call_id: str = Field(..., description="Active session ID", example="CA1234567890abcdef")

# --- Response Models ---

class AIResponse(BaseModel):
    """Unified system response for all call interactions"""
    call_id: str = Field(..., description="Active session ID")
    text_response: str = Field(..., description="Natural language response from Sarah", example="Sure, I can help you book an appointment with Dr. Smith.")
    audio_response: Optional[str] = Field(None, description="Base64 encoded audio synthesized by Sarvam TTS")
    should_end_call: bool = Field(False, description="Flag to terminate the telephony session")
    state: str = Field(..., description="Current state in the conversation flow", example="BOOKING_FLOW")

class AppointmentResult(BaseModel):
    """Result of an appointment management operation"""
    success: bool = Field(..., description="Whether the operation succeeded")
    appointment_id: Optional[str] = Field(None, description="Generated ID for new bookings")
    error: Optional[str] = Field(None, description="Error message if success is False")
    appointment_data: Optional[Any] = Field(None, description="Detailed appointment object")

class AvailableSlotsResponse(BaseModel):
    """Response containing available booking slots for a doctor/date"""
    date: str = Field(..., description="Requested date in YYYY-MM-DD", example="2026-03-15")
    slots: List[str] = Field(..., description="List of 24h format time strings", example=["09:00", "11:30", "15:00"])
