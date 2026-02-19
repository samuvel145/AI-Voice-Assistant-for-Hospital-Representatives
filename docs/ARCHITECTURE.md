# System Architecture - Sarah (Hospital AI Assistant)

## High-Level Component Diagram

```mermaid
graph TD
    User((User)) <--> |PSTN| Twilio[Twilio Voice]
    Twilio <--> |WebSocket Audio| Sarah[Sarah FastAPI Pod]
    Sarah <--> |Redis| SessionStore[(Redis Session Store)]
    Sarah <--> |HTTP| SarvamSTT[Sarvam STT]
    Sarah <--> |HTTP| SarvamLLM[Sarvam Conversation AI]
    Sarah <--> |HTTP| SarvamTTS[Sarvam TTS]
    Sarah --- |Prometheus| Metrics[Monitoring Stack]
```

## Call Flow Sequence Diagram

```mermaid
sequenceDiagram
    participant U as User
    participant T as Twilio
    participant S as Sarah (AI)
    participant R as Redis
    participant A as Sarvam AI

    U->>T: Dials Hospital Number
    T->>S: POST /twilio/voice
    S->>R: Initialize Session
    S-->>T: TwiML (Greeting + <Connect>)
    T->>S: WebSocket (Media Stream Start)
    loop Active Conversation
        U->>T: "I need to see a doctor"
        T->>S: Media Chunk (mu-law)
        S->>A: Transcribe (STT)
        A-->>S: "I need to see a doctor"
        S->>A: Infer Intent & Generate Response
        A-->>S: "Which department?" + Audio
        S-->>T: Media Chunk (AI Audio)
        T->>U: Plays response
    end
    U->>T: Hangs up
    T->>S: POST /twilio/status (completed)
    S->>R: Cleanup Session
```

## Audio Processing Pipeline

1. **Ingestion**: Twilio sends mu-law encoded 8kHz audio via WebSocket.
2. **Buffering**: `AudioProcessor` accumulates chunks and detects speech start/end.
3. **Transcription**: Buffered audio is sent to Sarvam STT in parallel.
4. **Logic**: `StateMachine` updates based on intent (e.g., BOOKING -> SELECT_SPECIALIZATION).
5. **Synthesis**: Sarvam TTS generates natural sounding response.
6. **Delivery**: mu-law chunks are streamed back to Twilio for immediate playback.

## Data Persistence
- **Mock Data**: Doctor listings and initial slots in `data/doctors.json`.
- **Session Data**: Active call state (slots, caller info, state) persisted in **Redis** with 30-minute TTL.
