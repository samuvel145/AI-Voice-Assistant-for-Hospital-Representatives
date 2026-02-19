# Twilio Configuration Guide

This guide covers the necessary steps to set up and configure your Twilio account for the Hospital AI Assistant.

## 1. Account Setup
- Create a [Twilio Account](https://www.twilio.com/).
- Note your **Account SID** and **Auth Token**.
- Add these to your `.env` or Kubernetes `Secret`.

## 2. Phone Number Configuration
- Purchase a voice-capable phone number.
- Navigate to **Develop -> Phone Numbers -> Active Numbers**.
- Click on your number and scroll to the **Voice & Fax** section.

## 3. Webhook Integration
Set the "A CALL COMES IN" webhook:
- **URL**: `https://your-domain.com/twilio/voice`
- **Method**: `HTTP POST`

Configure the Status Callback:
- **URL**: `https://your-domain.com/twilio/status`
- **Events**: `Completed`, `Failed`, `Busy`, `No Answer`.

## 4. Media Streams (Automatic)
The application automatically handles the WebSocket connection once the initial handshake is performed at `/twilio/voice`. Ensure your firewall allows outbound WebSocket traffic on port 443.

## 5. Testing with Twilio Console
- Use the **Call Logs** to debug webhook failures.
- Use **Twilio Dev Phone** or a real mobile device to test flow.
- Monitor the **Debugger** section for 502/504 errors (indicates server-side issues).

## 6. Production Checklist
- [ ] SSL Certificate verified (Twilio requires HTTPS for webhooks).
- [ ] Redis host/port configured in `.env.production`.
- [ ] Sarvam API Key validated.
- [ ] `MAX_CONCURRENT_CALLS` tuned based on instance size.
- [ ] TwiML fallbacks tested (what happens if WebSocket fails initially?).
