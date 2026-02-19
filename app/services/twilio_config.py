import os
import logging
from typing import Optional
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from app.config import settings

logger = logging.getLogger(__name__)

class TwilioConfig:
    """
    Configuration and client management for Twilio Telephony.
    """
    def __init__(self):
        self.account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        self.auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        self.phone_number = os.getenv("TWILIO_PHONE_NUMBER")
        self.base_url = os.getenv("BASE_URL", "http://localhost:8000")
        
        # Derived URLs for webhooks
        self.websocket_url = f"{self.base_url.replace('http', 'ws')}/ws/media"
        self.status_callback_url = f"{self.base_url}/call/status"

        if not self.account_sid or not self.auth_token:
            logger.warning("Twilio credentials missing. Telephony features will be disabled.")
            self.client = None
        else:
            try:
                self.client = Client(self.account_sid, self.auth_token)
                logger.info("Twilio client initialized successfully.")
            except Exception as e:
                logger.error(f"Failed to initialize Twilio client: {str(e)}")
                self.client = None

    def make_call(self, to_number: str) -> Optional[str]:
        """
        Initiate an outbound call.
        """
        if not self.client:
            logger.error("Cannot make call: Twilio client not initialized.")
            return None

        try:
            call = self.client.calls.create(
                to=to_number,
                from_=self.phone_number,
                url=f"{self.base_url}/call/incoming", # Initial TwiML instructions
                status_callback=self.status_callback_url,
                status_callback_event=['initiated', 'ringing', 'answered', 'completed']
            )
            logger.info(f"Call initiated to {to_number}. Call SID: {call.sid}")
            return call.sid
        except TwilioRestException as e:
            logger.error(f"Twilio error making call: {str(e)}")
            return None

    def get_call_status(self, call_sid: str) -> Optional[str]:
        """
        Retrieve the current status of a call.
        """
        if not self.client:
            return None

        try:
            call = self.client.calls(call_sid).fetch()
            return call.status
        except TwilioRestException as e:
            logger.error(f"Error fetching call status: {str(e)}")
            return None

    def end_call(self, call_sid: str) -> bool:
        """
        Hang up an active call.
        """
        if not self.client:
            return False

        try:
            self.client.calls(call_sid).update(status="completed")
            logger.info(f"Call {call_sid} ended.")
            return True
        except TwilioRestException as e:
            logger.error(f"Error ending call: {str(e)}")
            return False

# Singleton instance
twilio_manager = TwilioConfig()
