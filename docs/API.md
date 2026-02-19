# API Reference - Hospital AI Call Assistant

This document provides a detailed reference for all endpoints exposed by the Hospital AI Assistant, including Twilio webhooks, WebSocket media streams, and internal management APIs.

## Twilio Webhooks

### 1. Inbound Voice Webhook
**Endpoint**: `POST /twilio/voice`  
**Description**: Primary entry point for incoming calls. Twilio hits this URL when someone dials the hospital number.

**Form Parameters**:
- `CallSid`: Unique ID for the call.
- `From`: Caller's phone number.
- `To`: The hospital number called.

**Response**: (200 OK) TwiML XML
```xml
<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="Polly.Joanna">Hello! This is Sarah from Sarvam Hospital...</Say>
    <Connect>
        <Stream url="wss://your-domain.com/twilio/stream" />
    </Connect>
</Response>
```

### 2. Gather Webhook (Fallback)
**Endpoint**: `POST /twilio/gather`  
**Description**: Used as a fallback if the real-time stream is disconnected.

**Form Parameters**:
- `SpeechResult`: Transcription of what the user said.

---

## WebSocket Media Stream

**Endpoint**: `ws(s)://your-domain.com/twilio/stream`  
**Protocol**: Twilio Media Streams (JSON-wrapped mu-law)

### Outbound (Twilio to Sarah)
Twilio sends audio chunks and metadata:

- **event: start**: Metadata identifying the call.
- **event: media**: Payload containing `base64` encoded mu-law audio (20ms chunks).

### Inbound (Sarah to Twilio)
Sarah sends synthesized AI responses:

- **event: media**: AI audio response chunks.
- **event: clear**: Sent when the AI interrupts the user (barge-in).

---

## Internal / Management APIs

### 1. Initiate Session
**Endpoint**: `POST /call/incoming`  
**Body**: `IncomingCallRequest`
```json
{
    "call_id": "CA...",
    "caller_phone": "+1..."
}
```

### 2. Handle Speech (Direct)
**Endpoint**: `POST /call/speech`  
**Body**: `SpeechInput`

---

## Error Codes

| Code | Meaning | Handling Strategy |
|------|---------|-------------------|
| `CIRCUIT_OPEN` | AI Service (Sarvam) is down | Falls back to "Technical Difficulties" TwiML |
| `CAPACITY_REACHED` | Pod is over-loaded | Returns "Agents Busy" TwiML |
| `STALE_SESSION` | WebSocket disconnected | Client handles reconnection; Session persisted in Redis |
