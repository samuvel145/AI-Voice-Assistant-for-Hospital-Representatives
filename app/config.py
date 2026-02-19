import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # Sarvam AI API Credentials
    SARVAM_API_KEY: str = ""
    SARVAM_BASE_URL: str = "https://api.sarvam.ai"

    # Voice Settings
    VOICE_ID: str = "female_professional_01"
    VOICE_LANGUAGE: str = "en-IN"

    # Session and Timeout Settings
    SESSION_TIMEOUT_SECONDS: int = 300
    SILENCE_TIMEOUT_SECONDS: int = 15
    MAX_CLARIFICATION_ATTEMPTS: int = 2

    # Business Rules
    HOSPITAL_NAME: str = "Sarvam Hospital"
    ASSISTANT_NAME: str = "Sarah"

    # Twilio Settings
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_PHONE_NUMBER: str = ""
    BASE_URL: str = "https://your-domain.com"

    # Performance Config
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    MAX_CONCURRENT_CALLS_PER_POD: int = os.getenv("MAX_CONCURRENT_CALLS_PER_POD", 100)
    ENABLE_CALL_RECORDING: bool = os.getenv("ENABLE_CALL_RECORDING", "False").lower() == "true"

    # Business Logic
    APPOINTMENT_BOOKING_WINDOW_DAYS: int = 90

    # General App Settings
    APP_PORT: int = 8000
    DEBUG: bool = True

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()
