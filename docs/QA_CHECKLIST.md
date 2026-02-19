# QA Checklist - Hospital AI Call Assistant

This checklist must be completed and signed off prior to any production deployment of Sarah, the Hospital AI Call Assistant.

## Functional Testing

- [ ] **Incoming Call Connection**: Verify that the call connects and the initial greeting plays correctly.
- [ ] **Booking Flow**: Complete a successful appointment booking from start to finish.
- [ ] **Rescheduling**: Successfully reschedule an existing appointment using a valid ID.
- [ ] **Cancellation**: Successfully cancel an existing appointment.
- [ ] **Multi-Transaction Calls**: Book an appointment and then reschedule/cancel another within the same call session.
- [ ] **Out-of-Scope Handling**: Ask an unrelated question (e.g., "What's the weather?") and verify Sarah redirects the user back to hospital services.
- [ ] **Clarification Logic (Attempt 1)**: Speak unclearly and verify Sarah asks for clarification.
- [ ] **Reset Flow (Attempt 2)**: Speak unclearly twice and verify Sarah provides explicit redirect options (e.g., "Would you like to speak to an agent?").
- [ ] **Silence Timeout**: Remain silent for 15 seconds and verify Sarah ends the call gracefully.
- [ ] **Mid-Call Hangup**: Hang up mid-conversation and verify the session is discarded in Redis.
- [ ] **Slot Unavailability**: Try to book a slot that is already taken and verify proper error handling.
- [ ] **Full-Day Suggestions**: Attempt to book on a fully booked day and verify Sarah suggests the next available day.
- [ ] **Final Confirmation**: Ensure Sarah repeats all booking details (Doctor, Department, Date, Time) before confirming.
- [ ] **Dynamic Corrections**: Change a major detail (e.g., "Actually, make that for Dr. Smith") right before final confirmation.

## Audio Quality

- [ ] **Greeting Clarity**: Initial greeting should be clear, natural, and professional.
- [ ] **Professionalism**: AI responses should maintain a consistent, helpful tone.
- [ ] **Audio Glitches**: No audible "clicks", "pops", or static during the call.
- [ ] **Pacing**: Speech rate should be appropriate (not too fast for elderly callers).
- [ ] **Background Noise Resilience**: Sarah should handle moderate background noise without triggering false STT inputs.
- [ ] **PSTN Compatibility**: Audio must remain clear even on standard mobile/landline connections.

## Performance

- [ ] **Response Latency**: Core AI response latency (STT + LLM + TTS) should be < 3 seconds average.
- [ ] **WebSocket Stability**: Connections must remain open for the duration of a 10+ minute call.
- [ ] **Memory Leaks**: Monitor pod memory usage over 24 hours of sustained mock calls.
- [ ] **Concurrency**: Successfully handle 100+ concurrent calls via `locust` simulations.
- [ ] **Graceful Degradation**: Verify that the system provides "Busy" fallbacks when capacity is reached.

## Integration

- [ ] **Sarvam STT Accuracy**: Transcriptions should be >95% accurate for clear Indian accents.
- [ ] **Intent Classification**: Sarah correctly identifies user intent >90% of the time.
- [ ] **Entity Extraction**: Correctly pulls Date and Specialization >85% of the time.
- [ ] **TTS Voice Quality**: Voice sounds premium and lacks "robotic" artifacts.
- [ ] **Twilio Webhooks**: All webhooks trigger with correct parameters.
- [ ] **Media Streams**: mu-law streaming functions bi-directionally without drift.

## Error Handling

- [ ] **API Timeouts**: Sarvam API timeouts should be handled via the circuit breaker.
- [ ] **Resilience**: Twilio webhook errors or 5xx responses shouldn't crash the core engine.
- [ ] **Comprehensive Logging**: All audio processing and handler errors must be logged.
- [ ] **Fallback TwiML**: TwiML fallbacks trigger correctly when the backend is unreachable.
- [ ] **User-Friendly Errors**: Sarah never says "Internal Server Error"; she uses polite fallbacks.

## Security

- [ ] **Environment Protection**: Verify no API keys or secrets are committed to the codebase.
- [ ] **HTTPS Enforcement**: All Twilio webhooks must be served over HTTPS.
- [ ] **PII Redaction**: No sensitive user data (Phone Numbers, etc.) in logs.
- [ ] **Rate Limiting**: Effectively prevents pod-level resource exhaustion.
- [ ] **Input Sanitization**: All incoming webhook and WebSocket data is validated via Pydantic.

## Documentation Verification

- [ ] **README**: Accurate, complete, and contains all setup steps.
- [ ] **API Documentation**: OpenAPI/Swagger docs match the actual implementation.
- [ ] **Setup Guides**: A new developer can get the system running in < 30 minutes using `docs/TWILIO_SETUP.md`.
- [ ] **Operational Readiness**: The `docs/RUNBOOK.md` covers all common outage scenarios.

---
**Sign-off Date**: ____________________  
**QA Lead**: __________________________
