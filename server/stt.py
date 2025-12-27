from faster_whisper import WhisperModel
import os

class STT:
    def __init__(self, model_size="large-v3", device="cuda", compute_type="float16"):
        # Explicitly support 5080 (cuda)
        # print(f"Loading Whisper model: {model_size} on {device}...")
        self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
        # print("Whisper model loaded.")

    def transcribe(self, audio_data, language=None):
        """
        audio_data: numpy array (float32) or path to file
        language: optional language code (e.g. 'en'), None for auto-detect
        """
        segments, info = self.model.transcribe(audio_data, beam_size=5, language=language) 
        
        full_text = ""
        for segment in segments:
            full_text += segment.text + " "
        
        return full_text.strip()
    
    def translate(self, audio_data, target_lang="en"):
        # Faster whisper supports translation to English natively via task="translate"
        segments, info = self.model.transcribe(audio_data, beam_size=5, task="translate")
        full_text = ""
        for segment in segments:
            full_text += segment.text + " "
        return full_text.strip()
