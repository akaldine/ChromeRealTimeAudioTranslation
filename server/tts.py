import edge_tts
import io
import logging

logger = logging.getLogger("TTS")

class TTS:
    def __init__(self, voice="en-US-AvaNeural"):
        self.voice = voice
        logger.info(f"Initialized TTS with voice={voice}")

    async def speak(self, text) -> bytes:
        if not text:
            return None
            
        try:
            communicate = edge_tts.Communicate(text, self.voice)
            
            # edge-tts async generator
            audio_data = b""
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_data += chunk["data"]
            
            return audio_data
            
        except Exception as e:
            logger.error(f"TTS Error: {e}")
            return None
