// background.js
let offscreenCreating = null; // A promise to prevent double creation

async function createOffscreen() {
    const existingContexts = await chrome.runtime.getContexts({
        contextTypes: ['OFFSCREEN_DOCUMENT'],
        documentUrls: ['offscreen.html']
    });

    if (existingContexts.length > 0) {
        return;
    }

    // Create offscreen document
    if (offscreenCreating) {
        await offscreenCreating;
    } else {
        offscreenCreating = chrome.offscreen.createDocument({
            url: 'offscreen.html',
            reasons: ['USER_MEDIA'],
            justification: 'Recording tab audio for translation',
        });
        await offscreenCreating;
        offscreenCreating = null;
    }
}

// Listen for messages from popup
chrome.runtime.onMessage.addListener(async (msg, sender, sendResponse) => {
    if (msg.action === 'START_CAPTURE') {
        await createOffscreen();
        // Get the active tab
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        const streamId = await chrome.tabs.captureVisibleTab(tab.windowId, { format: 'png' });
        // Wait, captureVisibleTab is for screenshots. 
        // We need chrome.midiaDevices based tabCapture via streamId usually obtained in other ways or new API.
        // In MV3 offscreen, we can use getDisplayMedia or similar, but tabCapture.getMediaStreamId is standard flow.

        // Correct Flow for MV3 Tab Audio:
        // 1. Get streamId from `chrome.tabCapture.getMediaStreamId`.
        // 2. Send streamId to offscreen doc.
        // 3. Offscreen doc calls `navigator.mediaDevices.getUserMedia( { audio: { mandatory: { chromeMediaSource: 'tab', chromeMediaSourceId: streamId } } } )`

        chrome.tabCapture.getMediaStreamId({ targetTabId: tab.id }, async (streamId) => {
            console.log("Got streamId:", streamId, "Sending to offscreen...");
            await sendToOffscreen({
                target: 'offscreen',
                action: 'INIT_STREAM',
                streamId: streamId
            });
        });
    } else if (msg.action === 'STOP_CAPTURE') {
        try {
            chrome.runtime.sendMessage({
                target: 'offscreen',
                action: 'STOP_STREAM'
            }).catch(e => console.log("Could not send stop to offscreen (maybe already closed):", e));
        } catch (e) { console.log(e); }

        chrome.offscreen.closeDocument();
    } else if (msg.action === 'SPEAK') {
        chrome.tts.speak(msg.text, {
            lang: 'en-US',
            rate: 1.0
        });
    } else if (msg.action === 'OFFSCREEN_READY') {
        console.log("Offscreen document is ready.");
    }

});

// Helper to wait
function wait(ms) { return new Promise(resolve => setTimeout(resolve, ms)); }

async function sendToOffscreen(data) {
    try {
        await chrome.runtime.sendMessage(data);
    } catch (e) {
        console.warn("Retrying send to offscreen...", e);
        await wait(500);
        await chrome.runtime.sendMessage(data);
    }
}
