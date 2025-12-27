const WS_URL = "ws://127.0.0.1:8000/ws/audio";
let socket = null;
let audioContext = null;
let mediaStream = null;
let processor = null;
let source = null;

// Notify background that we remain
chrome.runtime.sendMessage({ target: 'background', action: 'OFFSCREEN_READY' });

console.log("Offscreen script loaded");

chrome.runtime.onMessage.addListener(async (msg, sender, sendResponse) => {
    // console.log("Offscreen received message:", msg);
    if (msg.target !== 'offscreen') return;

    console.log("Offscreen processing message:", msg.action);

    if (msg.action === 'INIT_STREAM') {
        startCapture(msg.streamId);
    } else if (msg.action === 'STOP_STREAM') {
        stopCapture();
    }
});

async function startCapture(streamId) {
    console.log("Starting capture for streamId:", streamId);

    try {
        mediaStream = await navigator.mediaDevices.getUserMedia({
            audio: {
                mandatory: {
                    chromeMediaSource: 'tab',
                    chromeMediaSourceId: streamId
                }
            },
            video: false
        });

        // Initialize WebSocket
        socket = new WebSocket(WS_URL);
        socket.binaryType = 'arraybuffer';

        socket.onopen = () => {
            console.log("WebSocket connected");
            setupAudioProcessing();
        };

        socket.onmessage = (event) => {
            handleServerMessage(event.data);
        };

        socket.onerror = (e) => console.error("WS Error:", e);

    } catch (e) {
        console.error("Capture failed:", e);
    }
}

function setupAudioProcessing() {
    audioContext = new AudioContext({ sampleRate: 16000 }); // Force 16k if possible, otherwise resample
    source = audioContext.createMediaStreamSource(mediaStream);

    // Create script processor (ScriptProcessor is deprecated but AudioWorklet is complex for single file MVP.
    // However, Offscreen allows AudioWorklet. Let's stick to ScriptProcessor for simplicity if it works, 
    // else stick to AudioWorklet. Deprecated in main thread, but maybe okay here. 
    // Safest and modern way is AudioWorklet, but requires separate file usually. 
    // Let's use createScriptProcessor for MVP speed, if it fails we switch.)

    // bufferSize 4096 is good balance
    processor = audioContext.createScriptProcessor(4096, 1, 1);

    source.connect(processor);
    // Connect source to destination to hear audio
    source.connect(audioContext.destination);

    // Also connect to processor for analysis
    processor.connect(audioContext.destination);

    processor.onaudioprocess = (e) => {
        if (!socket || socket.readyState !== WebSocket.OPEN) return;

        const inputData = e.inputBuffer.getChannelData(0);

        // Convert float32 to int16 (PCM)
        const pcmData = floatTo16BitPCM(inputData);
        socket.send(pcmData);
    };
}

function floatTo16BitPCM(input) {
    const output = new Int16Array(input.length);
    for (let i = 0; i < input.length; i++) {
        let s = Math.max(-1, Math.min(1, input[i]));
        output[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
    }
    return output.buffer;
}

function handleServerMessage(data) {
    if (data instanceof ArrayBuffer) {
        console.log("Received binary audio (" + data.byteLength + " bytes). Playing...");
        playAudio(data);
        return;
    }

    try {
        const msg = JSON.parse(data);
        if (msg.type === 'translation') {
            console.log("Translation: ", msg.text);
            // Optional: still send text to background/popup if you want to show it
        }
    } catch (e) {
        // console.log("Non-JSON message:", data);
    }
}

function playAudio(arrayBuffer) {
    if (!audioContext) return;

    // Decode MP3/WAV data
    audioContext.decodeAudioData(arrayBuffer, (decodedBuffer) => {
        const source = audioContext.createBufferSource();
        source.buffer = decodedBuffer;
        source.connect(audioContext.destination);
        source.start(0);
    }, (err) => {
        console.error("Error decoding audio:", err);
    });
}

function stopCapture() {
    if (socket) socket.close();
    if (processor) processor.disconnect();
    if (source) source.disconnect();
    if (audioContext) audioContext.close();
    if (mediaStream) mediaStream.getTracks().forEach(t => t.stop());
}
