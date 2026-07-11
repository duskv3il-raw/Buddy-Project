const RECEIVER_URLS = ['http://127.0.0.1:8766', 'http://localhost:8766'];

const button = document.getElementById('find-tabs-btn');
const captureButton = document.getElementById('capture-btn');
const output = document.getElementById('div-tabs-list');

let mediaRecorder;
let stream;
let isCapturing = false;
let selectedTabId = null;
let receiverUrl = RECEIVER_URLS[0];

async function pingReceiver() {
  for (const url of RECEIVER_URLS) {
    try {
      const response = await fetch(`${url}/health`);
      if (response.ok) {
        return url;
      }
    } catch (error) {
      // continue checking the next host
    }
  }
  return null;
}

function listTabs() {
  chrome.tabs.query({ currentWindow: true }, function (tabs) {
    const options = tabs
      .map((tab) => {
        const title = tab.title || tab.url || 'Untitled';
        const safeTitle = title.replace(/</g, '&lt;').replace(/>/g, '&gt;');
        const isSelected = selectedTabId === tab.id;
        return `<label style="display:block; margin-bottom:6px;">
          <input type="radio" name="tab-choice" value="${tab.id}" ${isSelected ? 'checked' : ''}>
          ${safeTitle}
        </label>`;
      })
      .join('');

    output.innerHTML = options || 'No tabs found';

    const radios = document.querySelectorAll('input[name="tab-choice"]');
    radios.forEach((radio) => {
      radio.addEventListener('change', function () {
        selectedTabId = Number(this.value);
      });
    });
  });
}

button.addEventListener('click', listTabs);

captureButton.addEventListener('click', async function () {
  if (isCapturing) {
    if (mediaRecorder) {
      mediaRecorder.stop();
    }
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
    }
    fetch(`${receiverUrl}/transcribe`, { method: 'POST' }).catch(() => {});
    isCapturing = false;
    captureButton.textContent = 'Start tab capture';
    output.innerHTML = 'Capture stopped';
    return;
  }

  try {
    const receiverReady = await pingReceiver();
    if (!receiverReady) {
      throw new Error('Local receiver not reachable. Start the Python server first.');
    }
    receiverUrl = receiverReady;

    fetch(`${receiverUrl}/reset`, { method: 'POST' }).catch(() => {});

    if (!selectedTabId) {
      const [activeTab] = await chrome.tabs.query({ active: true, currentWindow: true });
      selectedTabId = activeTab?.id || null;
    }

    if (!selectedTabId) {
      throw new Error('Please select a tab first');
    }

    await new Promise((resolve, reject) => {
      chrome.tabs.update(selectedTabId, { active: true }, () => {
        if (chrome.runtime.lastError) {
          reject(new Error(chrome.runtime.lastError.message));
          return;
        }
        resolve();
      });
    });

    const captureStream = await new Promise((resolve, reject) => {
      chrome.tabCapture.capture({ audio: true, video: false }, (capturedStream) => {
        if (chrome.runtime.lastError) {
          reject(new Error(chrome.runtime.lastError.message));
          return;
        }
        resolve(capturedStream);
      });
    });

    stream = captureStream;

    const audioChunks = [];
    mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });

    mediaRecorder.ondataavailable = (event) => {
      if (event.data.size > 0) {
        audioChunks.push(event.data);
        const blob = new Blob(audioChunks.slice(-1), { type: 'audio/webm' });
        const reader = new FileReader();
        reader.onloadend = function () {
          const arrayBuffer = reader.result;
          fetch(`${receiverUrl}/audio`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/octet-stream' },
            body: arrayBuffer
          }).catch(() => {});
        };
        reader.readAsArrayBuffer(blob);
      }
    };

    mediaRecorder.start(1000);
    isCapturing = true;
    captureButton.textContent = 'Stop tab capture';
    output.innerHTML = `Capturing audio from selected tab`;
  } catch (error) {
    output.innerHTML = `Capture failed: ${error.message || error}`;
  }
});

chrome.runtime.sendMessage({ type: 'extension-ready' });
