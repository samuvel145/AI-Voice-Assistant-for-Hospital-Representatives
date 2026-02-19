# Hospital AI Call Assistant - Sarah

Sarah is a high-performance, production-ready AI telephony assistant designed for hospital appointment management. Built with **FastAPI**, **Sarvam AI**, and **Twilio**, she handles real-time voice conversations, schedules appointments, and provides a comprehensive operational dashboard.

## 🚀 Quick Start (Local Development)

### 1. Prerequisites
- Python 3.10+
- [Local Redis](https://redis.io/docs/getting-started/) (for session management)
- [ngrok](https://ngrok.com/) (to expose the local server to Twilio)

### 2. Setup
```bash
# Clone the repository and navigate to the directory
# Install dependencies
pip install -r requirements.txt

# Create .env from example
cp .env.example .env
```

## 🔑 Configuration & API Keys

Update your `.env` file with the following required credentials:

| Variable | Description | Source |
|----------|-------------|--------|
| `SARVAM_API_KEY` | Key for STT/TTS/Conversation AI | [Sarvam Dashboard](https://dashboard.sarvam.ai/) |
| `TWILIO_ACCOUNT_SID` | Your Twilio Account SID | [Twilio Console](https://www.twilio.com/console) |
| `TWILIO_AUTH_TOKEN` | Your Twilio Auth Token | [Twilio Console](https://www.twilio.com/console) |
| `TWILIO_PHONE_NUMBER`| Your voice-enabled Twilio number | [Twilio Numbers](https://www.twilio.com/console/phone-numbers) |
| `BASE_URL` | Your ngrok or production domain | (e.g., `https://xyz.ngrok-free.app`) |

*Optional: Set `ENABLE_CALL_RECORDING=True` to enable the QA consent flow.*

### 3. Run the Server
```bash
python -m app.main
```
The server will start at `http://localhost:8000`.

### 4. Connect Twilio
- Start ngrok: `ngrok http 8000`
- Update your Twilio console with the ngrok URL: `https://<your-id>.ngrok-free.app/twilio/voice`

---

## 📊 Features & Dashboards

- **Interactive Voice Flow**: Natural conversations backed by Sarvam AI.
- **Operational Dashboard**: Access at `/dashboard` for real-time metrics.
- **API Documentation**: Interactive Swagger docs at `/docs`.
- **Performance Optimized**: Global connection pooling and Redis-backed session persistence.

---

## 📦 Production Deployment

Sarah is container-optimized and ready for Kubernetes or Docker Compose.

### Docker Compose
```bash
# Deploy with one command
./scripts/deploy_production.sh
```

### Kubernetes (HPA enabled)
```bash
kubectl apply -f k8s/
```

---

## 📚 Documentation Reference

- **[Architecture](docs/ARCHITECTURE.md)**: Deep dive into the system design.
- **[API Reference](docs/API.md)**: Webhook and WebSocket specifications.
- **[Twilio Setup](docs/TWILIO_SETUP.md)**: Step-by-step account configuration.
- **[Operations Runbook](docs/RUNBOOK.md)**: Deployment and incident response guides.
- **[QA Checklist](docs/QA_CHECKLIST.md)**: Pre-flight testing guide.

---

## 🛠️ Optional Features
Sarah supports **Optional Call Recording** with user consent. Toggle `ENABLE_CALL_RECORDING=True` in your environment to enable the consent flow.

## ⚖️ License
MIT License. See [LICENSE](LICENSE) for details.
