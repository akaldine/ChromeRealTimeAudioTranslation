import torch # type: ignore
import numpy as np
import logging
import time

logger = logging.getLogger("VAD")

class VAD:
    def __init__(self, threshold=0.5, sampling_rate=16000):
        self.model, utils = torch.hub.load(repo_or_dir='snakers4/silero-vad',
                                           model='silero_vad',
                                           force_reload=False,
                                           onnx=False) # Use standard torch model
        (self.get_speech_timestamps,
         self.save_audio,
         self.read_audio,
         self.VADIterator,
         self.collect_chunks) = utils
        
        self.threshold = threshold
        self.sampling_rate = sampling_rate
        self.validate_model(self.model, 'cuda' if torch.cuda.is_available() else 'cpu')

    def validate_model(self, model, device):
        model.to(device)
        model.eval()
        self.device = device
        # Reset iterator
        self.vad_iterator = self.VADIterator(self.model)

    def is_speech(self, audio_chunk: bytes, debug_timing: bool = False) -> bool:
        """
        Input: raw pcm bytes (int16), assumed 16000Hz mono
        Returns True if speech is detected in this chunk
        """
        start = time.perf_counter()
        
        # Convert bytes to float32 tensor
        audio_int16 = np.frombuffer(audio_chunk, dtype=np.int16)
        audio_float32 = audio_int16.astype(np.float32) / 32768.0
        tensor = torch.from_numpy(audio_float32).to(self.device)
        
        window_size_samples = 512 if self.sampling_rate == 16000 else 256
        probs = []
        
        # Process in windows
        for i in range(0, len(tensor), window_size_samples):
            chunk = tensor[i: i + window_size_samples]
            if len(chunk) < window_size_samples:
                # Pad with zeros if last chunk is too small
                pad_size = window_size_samples - len(chunk)
                chunk = torch.nn.functional.pad(chunk, (0, pad_size))
            
            speech_prob = self.model(chunk, self.sampling_rate).item()
            probs.append(speech_prob)
            
        result = max(probs) > self.threshold if probs else False
        
        if debug_timing:
            logger.info(f"[Timing] VAD Check: {time.perf_counter() - start:.5f}s")
            
        return result

    def process_chunk(self, audio_float32_tensor):
        """
        Uses VADIterator for stateful processing
        """
        speech_dict = self.vad_iterator(audio_float32_tensor, return_seconds=True)
        return speech_dict
