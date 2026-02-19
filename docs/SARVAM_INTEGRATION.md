# Sarvam AI Integration Guide

The Hospital AI Assistant uses **Sarvam AI** for high-quality Indian language support and professional voice interactions.

## Authentication
Authentication is handled via the `api-subscription-key` header.
- **Header**: `api-subscription-key: <your_key>`
- All requests are routed through `https://api.sarvam.ai`.

## Services Used

### 1. Speech-to-Text (STT)
- **Model**: Optimized for Indian accents.
- **Usage**: Chunks are processed in `SarvamSTTClient`.
- **Config**: Language is set to `hi-IN` or `en-IN` depending on environment.

### 2. Conversation AI (LLM)
- **Usage**: Used for intent classification, entity extraction (Date, Specialization), and response generation.
- **Implementation**: `SarvamConversationClient`.
- **System Prompt**: Sarah is a professional, empathetic assistant.

### 3. Text-to-Speech (TTS)
- **Voice Selection**: 
  - `female_professional_01` (Recommended)
  - `male_hindi` (Fallback/Dynamic)
- **Format**: `wav` (Converted to mu-law for telephony).

## Error Handling & Resilience
- **Retries**: Implemented using `tenacity` for all AI API calls (3 attempts with exponential backoff).
- **Circuit Breaker**: `SarvamCircuitBreaker` monitors failure rates. If the failure rate exceeds 50%, the circuit opens and the system provides a polite TwiML fallback.
- **Timeouts**: 
  - STT: 10 seconds.
  - Conversation: 15 seconds.
  - TTS: 12 seconds.

## Connection Pooling
To handle high concurrent traffic, the `HttpClientPool` utility ensures TCP connections to Sarvam are reused across all requests, minimizing overhead.
