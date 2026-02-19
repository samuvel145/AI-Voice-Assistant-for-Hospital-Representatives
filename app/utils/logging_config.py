import os
import logging
import logging.config
import structlog
from typing import Any, Dict

# Create logs directory if not exists
LOGS_DIR = os.path.join(os.getcwd(), "logs")
if not os.path.exists(LOGS_DIR):
    os.makedirs(LOGS_DIR)

def setup_logging():
    """
    Configures structured logging with separate outputs for different components.
    """
    
    # standard python logging config
    logging_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "plain": {
                "format": "%(message)s",
            },
            "structured": {
                "()": structlog.stdlib.ProcessorFormatter,
                "processor": structlog.processors.JSONRenderer(),
            },
        },
        "handlers": {
            "default": {
                "class": "logging.StreamHandler",
                "formatter": "plain",
            },
            "webhooks": {
                "class": "logging.FileHandler",
                "filename": os.path.join(LOGS_DIR, "twilio_webhooks.log"),
                "formatter": "structured",
            },
            "streams": {
                "class": "logging.FileHandler",
                "filename": os.path.join(LOGS_DIR, "media_streams.log"),
                "formatter": "structured",
            },
            "audio": {
                "class": "logging.FileHandler",
                "filename": os.path.join(LOGS_DIR, "audio_processing.log"),
                "formatter": "structured",
            },
            "conversation": {
                "class": "logging.FileHandler",
                "filename": os.path.join(LOGS_DIR, "conversation.log"),
                "formatter": "structured",
            },
        },
        "loggers": {
            "": {
                "handlers": ["default"],
                "level": "INFO",
            },
            "app.routes.twilio_routes": {
                "handlers": ["webhooks"],
                "level": "INFO",
                "propagate": False,
            },
            "app.services.twilio_stream_handler": {
                "handlers": ["streams"],
                "level": "INFO",
                "propagate": False,
            },
            "app.services.audio_processor": {
                "handlers": ["audio"],
                "level": "INFO",
                "propagate": False,
            },
            "app.services.conversation_handler": {
                "handlers": ["conversation"],
                "level": "INFO",
                "propagate": False,
            },
        },
    }

    logging.config.dictConfig(logging_config)

    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

class MetricsTracker:
    """
    Prometheus metrics tracker for the AI Assistant.
    """
    def __init__(self):
        # Call Metrics
        self.total_calls = Counter("hospital_total_calls", "Total incoming calls", ["status"])
        self.active_calls = Gauge("hospital_active_calls", "Current active calls")
        self.call_duration = Histogram("hospital_call_duration_seconds", "Duration of calls in seconds")
        
        # Audio/Stream Metrics
        self.stream_bytes = Counter("hospital_stream_bytes_total", "Total audio bytes processed")
        self.audio_quality = Gauge("hospital_audio_snr", "Estimated audio signal-to-noise ratio")
        
        # Latency Metrics
        self.response_latency = Histogram(
            "hospital_ai_response_latency_seconds",
            "Time from user speech to AI response",
            buckets=[0.5, 1.0, 2.0, 5.0, 10.0]
        )

    def get_metrics_content(self):
        return generate_latest(), CONTENT_TYPE_LATEST

metrics = MetricsTracker()

def get_logger(name: str):
    return structlog.get_logger(name)
