# Twilio Integration Testing Guide

This guide provides step-by-step instructions for testing the Hospital AI Call Assistant telephony integration, from local development to end-to-end voice testing.

## 1. Local Development Setup

To test Twilio webhooks and media streams locally, you need to expose your local server to the internet.

### A. Expose Local Server (ngrok)
1. **Install ngrok** (if not already installed):
   ```bash
   npm install -g ngrok
   ```
2. **Start your FastAPI application**:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
3. **Start ngrok tunnel**:
   ```bash
   ngrok http 8000
   ```
4. **Capture the HTTPS URL**: Copy the URL provided by ngrok (e.g., `https://abc-123.ngrok-free.app`).

### B. Configure Environment
Update your `.env` file with the ngrok URL:
```env
BASE_URL=https://your-ngrok-url.ngrok-free.app
```

---

## 2. Twilio Console Configuration

1. **Log in** to your [Twilio Console](https://console.twilio.com).
2. **Phone Number**: Navigate to **Develop > Phone Numbers > Manage > Active Numbers**. Buy a number if you don't have one.
3. **Configure Voice Webhook**:
   - In the "Voice & Fax" section, search for **A CALL COMES IN**.
   - Select **Webhook** and paste: `https://{your-ngrok-url}/twilio/voice`.
   - Set the method to **HTTP POST**.
4. **Configure Status Callback**:
   - Paste `https://{your-ngrok-url}/twilio/status` in the **Status Callback URL** field.
5. **Enable Media Streams**: The implementation uses `<Connect><Stream>` in the XML, which is enabled by default for all Twilio Voice numbers.

---

## 3. Test Scenarios

Execute these scenarios by calling your Twilio phone number:

| Scenario | Expected Result |
| :--- | :--- |
| **Initial Greeting** | Sarah greets you: "Welcome to City General Hospital..." |
| **Full Booking Flow** | Provide patient name, doctor, date, and time. Sarah confirms the appointment. |
| **Rescheduling** | Call back and ask to change a booking. Sarah handles the transition to "RESCHEDULING". |
| **Cancellation** | Ask to cancel an appointment. Sarah confirms cancellation and closes the call. |
| **Unclear Speech** | Mummel or whisper. Sarah should ask you to repeat or clarify with a friendly fallback. |
| **Silence Timeout** | Stop speaking for 15 seconds. Sarah should check if you're there and eventually hang up. |
| **Interruption** | Speak while Sarah is giving a long response. She should stop and listen to your new input. |
| **Out-of-Scope** | Ask about the weather. Sarah should politely steer the conversation back to hospital services. |

---

## 4. Debugging & Monitoring

### A. Twilio Tools
- **Twilio Debugger**: Check the [Debugger](https://console.twilio.com/us1/monitor/logs/debugger) for 11200 series errors (TwiML failures).
- **Call Logs**: View real-time logs under **Monitor > Logs > Calls**.

### B. Local Monitoring
- **FastAPI Logs**: Watch your terminal for `INFO` and `ERROR` logs from the `ConversationHandler`.
- **WebSocket Messages**: If using a browser debugger or ngrok's web UI (`http://127.0.0.1:4040`), you can inspect the binary `media` frames.

---

## 5. Troubleshooting Common Issues

### ❌ WebSocket Connection Fails
- **Cause**: The `BASE_URL` in `.env` is incorrect or missing the `wss://` protocol conversion logic.
- **Fix**: Ensure `twilio_manager.websocket_url` correctly generates a `wss://` URL from your ngrok HTTPS URL.

### ❌ "An Error Has Occurred" (Twilio Voice)
- **Cause**: Invalid TwiML XML format.
- **Fix**: Check `app/utils/twiml_helpers.py` for correct XML tag closing. Use the Twilio Debugger to see the exact error line.

### ❌ High Latency / Audio Lag
- **Cause**: Slow internet or STT/TTS processing delay.
- **Fix**: Ensure you are using the closest region in your Sarvam AI config. Optimize buffer sizes in `AudioBuffer`.

### ❌ AI Doesn't Hear You
- **Cause**: VAD threshold is too high or audio bits-per-sample mismatch.
- **Fix**: Check `AudioProcessor.detect_speech` threshold and logs in `TwilioStreamHandler`.
