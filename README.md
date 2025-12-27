# V2Vg - Realtime Voice Translator

Real-time voice-to-voice translator for Chrome tabs using a local LLM.

## Setup Instructions

### Prerequisites
- Python 3.10+
- CUDA-compatible GPU (RTX 5080 recommended)
- Google Chrome

### 1. Server Setup
The backend server processes audio and handles translation.

1.  Navigate to the server directory:
    ```bash
    cd server
    ```
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
3.  Run the server:
    ```bash
    python main.py
    ```
    The server will start on `http://127.0.0.1:8000`.

### 2. Extension Setup
The Chrome extension captures audio from the current tab.

1.  Open Chrome and navigate to `chrome://extensions`.
2.  Enable **Developer mode** in the top right corner.
3.  Click **Load unpacked**.
4.  Select the `extension` directory from this repository (`.../v2vg/extension`).
5.  Pin the extension to your toolbar for easy access.

### 3. Usage
1.  Ensure the server is running (`python main.py`).
2.  Open a Chrome tab with audio/video (e.g., YouTube).
3.  Click the V2Vg extension icon and click "Start".
4.  The server console will print the English translation of the audio in real-time.

### 4. Configuration & CLI Options

The server supports several configurations for different hardware and use-cases.

**Basic Usage:**
```powershell
python main.py
```

**Options:**

| Flag | Description | Default |
| :--- | :--- | :--- |
| `--model [MODEL]` | Faster-Whisper model size (e.g. `large-v3-turbo`) | `large-v3-turbo` |
| `--no-vad` | Disable Voice Activity Detection (translates continuously every 3s) | Enabled |
| `--debug-timing` | Enable performance timing logs for each stage | Disabled |

**Advanced Translation Modes:**

**1. Standard (Default)**
Transcribes and translates directly using Faster-Whisper. Best for speed and general use.
```powershell
python main.py
```


**3. Ollama (Two-Step)**
Transcribes with Whisper, then sends text to an external Ollama instance.
*Requires Ollama running.*
```powershell
python main.py --use-ollama --ollama-model llama3
```

## System Architecture

### proper Models
- **Voice Activity Detection (VAD)**: [Silero VAD](https://github.com/snakers4/silero-vad) is used to detect speech segments and filter out silence.
- **Speech-to-Text & Translation**: [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper) with the `distil-large-v3` model. This runs locally on your GPU (CUDA) to translate detected speech into English text with high accuracy and speed.

### User Experience
- **Non-Intrusive**: The extension runs in the background. It captures audio from the active tab without stopping playback.
- **Audio Passthrough**: You continue to hear the original audio from the tab while the translation happens.
- **Local Privacy**: All audio processing happens on your local machine; voice data is never sent to the cloud.
