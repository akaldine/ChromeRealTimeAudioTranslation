import uvicorn
import os
import sys

# Windows-specific DLL fix for CTranslate2/Faster-Whisper
if sys.platform == "win32":
    try:
        import nvidia.cudnn
        import nvidia.cublas
        import os
        
        def add_dll_path(module, name):
            try:
                base_path = None
                if hasattr(module, '__file__') and module.__file__:
                    base_path = os.path.dirname(module.__file__)
                elif hasattr(module, '__path__'):
                    base_path = list(module.__path__)[0]
                
                if base_path:
                    bin_path = os.path.join(base_path, 'bin')
                    if os.path.exists(bin_path):
                        os.add_dll_directory(bin_path)
                        os.environ['PATH'] = bin_path + os.pathsep + os.environ['PATH']
                        print(f"Added {name} DLL path: {bin_path}")
                    else:
                         print(f"Warning: {name} bin path not found at {bin_path}")
                else:
                    print(f"Warning: Could not resolve path for {name}")
            except Exception as e:
                print(f"Failed to add DLL path for {name}: {e}")

        add_dll_path(nvidia.cudnn, "CuDNN")
        add_dll_path(nvidia.cublas, "CuBLAS")
        
    except Exception as e:
        print(f"Warning: Could not import or add NVIDIA DLL directories: {e}")

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import logging
import asyncio
from audio_processor import AudioProcessor
from vad import VAD
from stt import STT
from llm_translator import OllamaTranslator
from tts import TTS

from contextlib import asynccontextmanager

# Configure logging
logging.basicConfig(level=logging.WARNING)

# --- Logging Configuration ---
# Set the level for our internal modules here for easy toggling
INTERNAL_LOG_LEVEL = logging.WARNING 

logging.getLogger("V2VgServer").setLevel(INTERNAL_LOG_LEVEL )
logging.getLogger("AudioProcessor").setLevel(INTERNAL_LOG_LEVEL )
logging.getLogger("VAD").setLevel(INTERNAL_LOG_LEVEL)
logging.getLogger("OllamaTranslator").setLevel(INTERNAL_LOG_LEVEL)
logging.getLogger("TTS").setLevel(INTERNAL_LOG_LEVEL)

# Silence external libraries
logging.getLogger("uvicorn").setLevel(INTERNAL_LOG_LEVEL)
logging.getLogger("faster_whisper").setLevel(INTERNAL_LOG_LEVEL)
logging.getLogger("httpx").setLevel(INTERNAL_LOG_LEVEL)
logging.getLogger("httpcore").setLevel(INTERNAL_LOG_LEVEL)

logger = logging.getLogger("V2VgServer")

# Global models
models = {}
SERVER_CONFIG = {"vad": True, "model": "large-v3-turbo", "use_ollama": False, "ollama_model": "llama3", "debug_timing": False}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load models on startup
    print("Loading models...")
    print(f"Configuration: VAD={SERVER_CONFIG['vad']}, Model={SERVER_CONFIG['model']}")
    print(f"Ollama Mode: {SERVER_CONFIG['use_ollama']}")
    
    models["vad"] = VAD()
    models["stt"] = STT(model_size=SERVER_CONFIG["model"], device="cuda", compute_type="float16")
    
    # "ollama" key in models is used generically for the translator instance in AudioProcessor
    if SERVER_CONFIG["use_ollama"]:
        models["ollama"] = OllamaTranslator(model=SERVER_CONFIG["ollama_model"])
    else:
        models["ollama"] = None

    models["tts"] = TTS()
        
    print("Models loaded.")
    yield
    # Clean up
    models.clear()

app = FastAPI(lifespan=lifespan)



app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for extension access
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"status": "ok", "message": "V2Vg Server Running"}

@app.websocket("/ws/audio")
async def audio_endpoint(websocket: WebSocket):
    await websocket.accept()
    # logger.info("WebSocket connection accepted")
    
    # Initialize processor with global models
    processor = AudioProcessor(
        vad_instance=models["vad"], 
        stt_instance=models["stt"],
        vad_enabled=SERVER_CONFIG["vad"],
        ollama_instance=models.get("ollama"),
        debug_timing=SERVER_CONFIG.get("debug_timing", False)
    ) 

    
    try:
        while True:
            # Receive audio chunk (binary)
            logger.debug("Awaiting audio chunk...")
            data = await websocket.receive_bytes()
            
            duration = len(data) / (16000 * 2) # 16kHz * 2 bytes/sample
            logger.debug(f"Received {len(data)} bytes ({duration:.2f}s audio)")
            
            # Process
            # We assume client sends raw PCM S16LE 16kHz mono
            logger.debug("Processing stream...")
            translation = processor.process_stream(data)
            
            if translation:
                # JUST PRINT THE TRANSLATION
                print(f"Translation: {translation}")
                # await websocket.send_json({"type": "translation", "text": translation})
                
                # TTS
                try:
                    audio_bytes = await models["tts"].speak(translation)
                    if audio_bytes:
                        logger.debug(f"Sending {len(audio_bytes)} bytes of TTS audio")
                        await websocket.send_bytes(audio_bytes)
                except Exception as e:
                    logger.error(f"TTS generation failed: {e}")
            
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"Error in websocket loop: {e}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="V2Vg Server")
    parser.add_argument("--no-vad", action="store_true", help="Disable VAD (Voice Activity Detection)")
    parser.add_argument("--model", type=str, default="large-v3-turbo", help="Faster-Whisper model size (e.g. large-v3-turbo)")
    parser.add_argument("--use-ollama", action="store_true", help="Use Ollama for translation (Two-Step: STT -> Ollama)")
    parser.add_argument("--ollama-model", type=str, default="llama3", help="Ollama model name (default: llama3)")
    parser.add_argument("--debug-timing", action="store_true", help="Enable performance timing logs for each stage")
    
    args = parser.parse_args()
    
    # Store config globally
    SERVER_CONFIG["vad"] = not args.no_vad
    SERVER_CONFIG["model"] = args.model
    SERVER_CONFIG["use_ollama"] = args.use_ollama
    SERVER_CONFIG["ollama_model"] = args.ollama_model
    SERVER_CONFIG["debug_timing"] = args.debug_timing
    
    uvicorn.run(app, host="127.0.0.1", port=8000)
