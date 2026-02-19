from twilio.twiml.voice_response import VoiceResponse, Connect, Stream, Gather, Record

class TwiMLHelper:
    """
    Helper class to generate TwiML XML responses for Twilio Voice.
    Uses professional voice settings (Polly.Joanna).
    """
    DEFAULT_VOICE = "Polly.Joanna"
    DEFAULT_LANGUAGE = "en-US"

    @staticmethod
    def generate_busy_twiml() -> str:
        """TwiML for capacity overload."""
        return '<?xml version="1.0" encoding="UTF-8"?><Response><Say>Sorry, all our agents are currently busy. Please call back in a few minutes.</Say><Hangup/></Response>'

    @classmethod
    def generate_greeting_twiml(
        cls, 
        greeting_text: str, 
        stream_url: str, 
        status_callback_url: str,
        start_recording: bool = False
    ) -> str:
        """
        Generate TwiML for the initial call greeting and media stream connection.
        """
        response = VoiceResponse()
        
        if start_recording:
            response.record(
                max_length=3600,
                recording_status_callback="/twilio/recording-callback",
                transcribe=False
            )

        # Professional greeting
        response.say(greeting_text, voice=cls.DEFAULT_VOICE, language=cls.DEFAULT_LANGUAGE)
        
        # Connect to media stream for real-time AI processing
        connect = Connect()
        stream = Stream(url=stream_url)
        connect.append(stream)
        response.append(connect)
        
        return str(response)

    @classmethod
    def generate_consent_twiml(cls, action_url: str) -> str:
        """TwiML for requesting recording consent."""
        response = VoiceResponse()
        gather = Gather(input="speech", action=action_url, timeout=3, hits=1)
        gather.say(
            "This call may be recorded for quality assurance and training purposes. Do you consent?",
            voice=cls.DEFAULT_VOICE,
            language=cls.DEFAULT_LANGUAGE
        )
        response.append(gather)
        # If they don't say anything, we fall back to the action_url anyway
        response.redirect(action_url)
        return str(response)

    @classmethod
    def generate_response_twiml(cls, response_text: str, should_end_call: bool = False) -> str:
        """
        Generate TwiML for an AI response.
        If should_end_call is True, hangs up after saying the response.
        Otherwise, continues waiting for input (if configured as fallback).
        """
        response = VoiceResponse()
        response.say(response_text, voice=cls.DEFAULT_VOICE, language=cls.DEFAULT_LANGUAGE)
        
        if should_end_call:
            response.hangup()
            
        return str(response)

    @classmethod
    def generate_gather_twiml(cls, prompt_text: str, action_url: str) -> str:
        """
        Generate TwiML using <Gather> for speech/DTMF input (fallback mechanism).
        """
        response = VoiceResponse()
        gather = Gather(input="speech", action=action_url, timeout=5, enhance=True)
        gather.say(prompt_text, voice=cls.DEFAULT_VOICE, language=cls.DEFAULT_LANGUAGE)
        response.append(gather)
        
        return str(response)

    @classmethod
    def generate_error_twiml(cls, error_message: str) -> str:
        """
        Generate TwiML for error scenarios, providing a message and hanging up.
        """
        response = VoiceResponse()
        response.say("I apologize, we're experiencing technical difficulties.", 
                     voice=cls.DEFAULT_VOICE, language=cls.DEFAULT_LANGUAGE)
        response.say(error_message, voice=cls.DEFAULT_VOICE, language=cls.DEFAULT_LANGUAGE)
        response.hangup()
        
        return str(response)

# Default instance for easy import
twiml_helper = TwiMLHelper()
