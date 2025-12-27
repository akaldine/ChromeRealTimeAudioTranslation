document.getElementById('startBtn').addEventListener('click', () => {
    chrome.runtime.sendMessage({ action: 'START_CAPTURE' });
    document.getElementById('status').innerText = "Status: Running...";
});

document.getElementById('stopBtn').addEventListener('click', () => {
    chrome.runtime.sendMessage({ action: 'STOP_CAPTURE' });
    document.getElementById('status').innerText = "Status: Stopped";
});
