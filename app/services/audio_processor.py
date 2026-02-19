import base64
import audioop
from typing import Optional, Tuple
import numpy as np
from scipy.signal import resample
from app.utils.logging_config import get_logger

logger = get_logger(__name__)

class AudioProcessor:
    """
    Utility class for audio format conversion, resampling, and processing.
    Handles Twilio's mulaw (8kHz) and AI service requirements (usually 16kHz PCM).
    """
    
    @staticmethod
    def mulaw_to_linear_pcm(mulaw_bytes: bytes) -> bytes:
        """
        Decode G.711 mulaw (8-bit) to 16-bit linear PCM.
        """
        try:
            return audioop.ulaw2lin(mulaw_bytes, 2)
        except audioop.error as e:
            logger.error(f"Error decoding mulaw to PCM: {str(e)}")
            return b""

    @staticmethod
    def linear_pcm_to_mulaw(pcm_bytes: bytes) -> bytes:
        """
        Encode 16-bit linear PCM to G.711 mulaw.
        """
        try:
            return audioop.lin2ulaw(pcm_bytes, 2)
        except audioop.error as e:
            logger.error(f"Error encoding PCM to mulaw: {str(e)}")
            return b""

    @staticmethod
    def resample_audio(audio_bytes: bytes, from_rate: int, to_rate: int) -> bytes:
        """
        Resample 16-bit linear PCM audio.
        Uses scipy for high-quality resampling or audioop for simple cases.
        """
        if from_rate == to_rate:
            return audio_bytes

        try:
            # Using audioop for standard rates as it's faster and handles bytes directly
            state = None
            resampled, state = audioop.ratecv(audio_bytes, 2, 1, from_rate, to_rate, state)
            return resampled
        except audioop.error as e:
            logger.error(f"Error resampling with audioop: {str(e)}")
            
            # Fallback to scipy for more complex resampling if needed
            # (Requires converting bytes to numpy array)
            pcm_array = np.frombuffer(audio_bytes, dtype=np.int16)
            number_of_samples = int(len(pcm_array) * to_rate / from_rate)
            resampled_array = resample(pcm_array, number_of_samples).astype(np.int16)
            return resampled_array.tobytes()

    @staticmethod
    def base64_encode(bytes_data: bytes) -> str:
        return base64.b64encode(bytes_data).decode('utf-8')

    @staticmethod
    def base64_decode(base64_str: str) -> bytes:
        return base64.b64decode(base64_str)

    @staticmethod
    def detect_speech(audio_chunk: bytes, threshold: int = 500) -> bool:
        """
        Detect if an audio chunk (16-bit PCM) contains speech based on RMS power.
        """
        if not audio_chunk:
            return False
        
        rms = audioop.rms(audio_chunk, 2)
        return rms > threshold

class AudioBuffer:
    """
    Accumulator for real-time audio chunks with flush logic.
    """
    def __init__(self, sample_rate: int = 8000, bit_depth: int = 16):
        self.sample_rate = sample_rate
        self.bytes_per_sample = bit_depth // 8
        self.buffer = bytearray()
        self.silence_chunks = 0

    def accumulate(self, audio_chunk: bytes):
        """Append new audio data to the buffer."""
        self.buffer.extend(audio_chunk)

    def get_buffer_duration(self) -> float:
        """Calculate current buffer duration in seconds."""
        samples = len(self.buffer) / self.bytes_per_sample
        return samples / self.sample_rate

    def should_flush(self, min_duration: float = 1.0) -> bool:
        """Check if the buffer has enough data to be processed."""
        return self.get_buffer_duration() >= min_duration

    def flush(self) -> bytes:
        """Return the current buffer contents and clear it."""
        data = bytes(self.buffer)
        self.buffer = bytearray()
        return data

    def detect_silence(self, duration_threshold: float = 1.5) -> bool:
        """
        Check if the recent accumulated data suggests significant silence.
        (Simplified: would normally track chunk-level silences)
        """
        return self.get_buffer_duration() >= duration_threshold
