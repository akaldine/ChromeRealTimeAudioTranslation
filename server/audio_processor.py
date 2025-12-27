import numpy as np
import collections
import time
from vad import VAD
from stt import STT
import logging

logger = logging.getLogger("AudioProcessor")

class AudioProcessor:
    def __init__(self, vad_instance=None, stt_instance=None, vad_enabled=True, ollama_instance=None, debug_timing=False):
        self.vad = vad_instance if vad_instance else VAD()
        self.stt = stt_instance if stt_instance else STT(model_size="large-v3-turbo", device="cuda", compute_type="float16") 
        self.vad_enabled = vad_enabled
        self.ollama = ollama_instance # If None, regular translation
        self.debug_timing = debug_timing
        
        self.buffer = collections.deque()
        self.sample_rate = 16000
        self.is_speaking = False
        self.speech_buffer = []

    def _handle_translation(self, audio_data):
        start_time = time.perf_counter()
        
        if self.ollama:
            # 1. Transcribe (detect language)
            t0 = time.perf_counter()
            transcript = self.stt.transcribe(audio_data)
            t1 = time.perf_counter()
            
            if not transcript: return None
            
            # 2. Translate with Ollama/LocalLLM
            t2 = time.perf_counter()
            translation = self.ollama.translate(transcript)
            t3 = time.perf_counter()
            
            if self.debug_timing:
                logger.info(f"[Timing] STT: {t1-t0:.3f}s | LLM Translate: {t3-t2:.3f}s | Total: {t3-start_time:.3f}s")
                
            return translation
        else:
            # Standard Faster-Whisper Translation
            text = self.stt.translate(audio_data)
            if self.debug_timing:
                logger.info(f"[Timing] E2E Translation: {time.perf_counter()-start_time:.3f}s")
            return text

    def process_stream(self, chunk_bytes):
        """
        Ingest audio chunk (pcm_s16le, 16000Hz).
        Return predicted text if a phrase is completed, else None.
        """
        # Convert to float32 for VAD and STT
        data_int16 = np.frombuffer(chunk_bytes, dtype=np.int16)
        data_float32 = data_int16.astype(np.float32) / 32768.0
        
        if not self.vad_enabled:
             # VAD OFF: Accumulate until we hit ~3 seconds then translate
             self.speech_buffer.append(data_float32)
             full_audio = np.concatenate(self.speech_buffer)
             if len(full_audio) > self.sample_rate * 1: # 3 seconds
                 # logger.info("VAD Off: Processing 3s chunk...")
                 self.speech_buffer = [] # clear
                 return self._handle_translation(full_audio)
             return None

        # Check VAD
        is_speech_now = False
        try:
             # Timing is now handled inside self.vad.is_speech if debug_timing is True
             is_speech_now = self.vad.is_speech(chunk_bytes, debug_timing=self.debug_timing)
        except Exception as e:
            logger.error(f"VAD Error: {e}")

        # State machine
        if is_speech_now:
            if not self.is_speaking:
                 logger.info("VAD: Speech detected. Accumulating...")
                 if self.debug_timing: self.speech_start_time = time.perf_counter()
            self.is_speaking = True
            self.speech_buffer.append(data_float32)
            
            # Check accumulated duration for periodic translation
            # Calculate duration: num_chunks * chunk_size (512) / sample_rate (16000)
            # OR just sum lengths if variable (it's fixed 512 usually but safer to sum)
            current_duration = len(self.speech_buffer) * 512 / self.sample_rate 
            
            if current_duration >= 0.7:
                logger.info(f"VAD: continuous speech > 0.7s. Translating intermediate segment.")
                
                full_audio = np.concatenate(self.speech_buffer)
                self.speech_buffer = [] # Clear buffer for next segment
                
                if self.debug_timing: 
                    # Reset timing for next segment
                    self.speech_start_time = time.perf_counter()
                
                # We return the translation immediately. 
                # Note: The server loop sends it. 
                # This doesn't stop VAD state; is_speaking remains True.
                return self._handle_translation(full_audio)
        else:
            if self.is_speaking:
                # Speech just ended (or pause)
                logger.info("VAD: Speech ended. Processing segment...")
                self.is_speaking = False
                
                if not self.speech_buffer:
                    logger.info("VAD: Buffer empty (already flushed). Ignoring.")
                    return None
                
                # Process the accumulated speech
                full_audio = np.concatenate(self.speech_buffer)
                self.speech_buffer = [] # clear
                
                if self.debug_timing and hasattr(self, 'speech_start_time'):
                    logger.info(f"[Timing] Accumulated Speech Duration: {time.perf_counter() - self.speech_start_time:.3f}s")

                if len(full_audio) > self.sample_rate * 0.5: # min 0.5s
                    # logger.info("Processing detected speech segment...")
                    return self._handle_translation(full_audio)
                else:
                    logger.info("VAD: Segment too short, discarding.")
            else:
                # Silence continues, ignore
                pass
        
        return None
