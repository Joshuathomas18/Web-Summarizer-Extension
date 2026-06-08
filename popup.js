const API_BASE = 'http://127.0.0.1:7864';

// UI Elements
const btn = document.getElementById('runBtn');
const output = document.getElementById('output');
const statusDot = document.getElementById('statusDot');
const statusText = document.getElementById('statusText');
const cacheBadge = document.getElementById('cacheBadge');
const recContainer = document.getElementById('recContainer');
const recTopics = document.getElementById('recTopics');
const qaSection = document.getElementById('qaSection');
const qaInput = document.getElementById('qaInput');
const qaBtn = document.getElementById('qaBtn');
const qaAnswer = document.getElementById('qaAnswer');

let currentTabUrl = "";

// Initialize popup and check cache
async function init() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab) {
    output.innerText = "Error tracking target window.";
    return;
  }
  currentTabUrl = tab.url;

  try {
    statusText.innerText = "Checking cache...";
    const res = await fetch(`${API_BASE}/check_cache?url=${encodeURIComponent(currentTabUrl)}`);
    const data = await res.json();

    if (data.cached) {
      cacheBadge.style.display = 'inline-block';
      output.innerHTML = parseMarkdown(data.summary);
      renderRecommendations(data.recommendations);
      qaSection.style.display = 'block';
      statusText.innerText = "Loaded from cache";
      statusDot.style.backgroundColor = '#10b981';
    } else {
      cacheBadge.style.display = 'none';
      output.innerText = "Webpage has not been summarized yet. Click the button to start agent analysis.";
      statusText.innerText = "Ready";
    }
  } catch (e) {
    console.error(e);
    statusText.innerText = "Offline";
  }
}

// Markdown parser
function parseMarkdown(md) {
  let html = md
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");

  html = html.replace(/^###\s+(.*$)/gim, '<h3>$1</h3>');
  html = html.replace(/^##\s+(.*$)/gim, '<h2>$1</h2>');
  html = html.replace(/^#\s+(.*$)/gim, '<h1>$1</h1>');
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/^\s*[\*\-]\s+(.*$)/gim, '<span class="bullet-item">• $1</span>');
  html = html.replace(/\n/g, '<br>');

  return html;
}

// Render recommendations
function renderRecommendations(topics) {
  recTopics.innerHTML = "";
  if (topics && topics.length > 0) {
    topics.forEach(topic => {
      const pill = document.createElement('div');
      pill.className = 'topic-pill';
      pill.innerText = topic;
      pill.addEventListener('click', () => {
        qaInput.value = `Tell me more about: ${topic}`;
        askQuestion();
      });
      recTopics.appendChild(pill);
    });
    recContainer.style.display = 'block';
  } else {
    recContainer.style.display = 'none';
  }
}

// Ask question
async function askQuestion() {
  const question = qaInput.value.trim();
  if (!question) return;

  qaInput.value = "";
  qaAnswer.style.display = 'block';
  qaAnswer.innerText = "Thinking...";
  qaAnswer.scrollTop = qaAnswer.scrollHeight;

  try {
    const res = await fetch(`${API_BASE}/qa`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: currentTabUrl, question: question })
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || `HTTP Error ${res.status}`);
    }

    const data = await res.json();
    qaAnswer.innerHTML = `<strong>Q:</strong> ${question}<br><br><strong>A:</strong> ${parseMarkdown(data.answer)}`;
  } catch (e) {
    qaAnswer.innerText = `Error obtaining answer: ${e.message}`;
  }
}

// Summarize action
btn.addEventListener('click', async () => {
  btn.disabled = true;
  output.innerText = "Spawning LangGraph agent pipeline...\n";
  statusDot.classList.add('active');
  statusDot.style.backgroundColor = '#10b981';
  statusText.innerText = "Spawning Graph...";
  recContainer.style.display = 'none';
  qaSection.style.display = 'none';
  qaAnswer.style.display = 'none';

  chrome.scripting.executeScript({
    target: { tabId: (await chrome.tabs.query({ active: true, currentWindow: true }))[0].id },
    func: () => document.body.innerText
  }, async (selection) => {
    if (!selection || !selection[0]) {
      output.innerText = "Unreadable target source text container.";
      statusDot.classList.remove('active');
      statusDot.style.backgroundColor = '#ef4444';
      statusText.innerText = "Extraction Failed";
      btn.disabled = false;
      return;
    }

    try {
      statusText.innerText = "Running Agents...";
      const res = await fetch(`${API_BASE}/summarize_stream_status`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: selection[0].result, url: currentTabUrl })
      });

      if (!res.ok) throw new Error(`HTTP network error: ${res.status}`);

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      output.innerText = "";
      statusText.innerText = "Streaming...";

      let cumulativeText = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        cumulativeText += decoder.decode(value, { stream: true });
        output.innerHTML = parseMarkdown(cumulativeText);
        output.scrollTop = output.scrollHeight;
      }

      statusText.innerText = "Finalizing state...";
      
      // Fetch the updated cache to retrieve recommended topics and clean state
      const cacheRes = await fetch(`${API_BASE}/check_cache?url=${encodeURIComponent(currentTabUrl)}`);
      const cacheData = await cacheRes.json();
      
      if (cacheData.cached) {
        cacheBadge.style.display = 'inline-block';
        renderRecommendations(cacheData.recommendations);
      }
      
      qaSection.style.display = 'block';
      statusText.innerText = "Success";
      statusDot.style.backgroundColor = '#10b981';
    } catch (e) {
      output.innerText = `Pipeline breakdown: ${e.message}`;
      statusDot.style.backgroundColor = '#ef4444';
      statusText.innerText = "Error";
    } finally {
      statusDot.classList.remove('active');
      btn.disabled = false;
    }
  });
});

qaBtn.addEventListener('click', askQuestion);
qaInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') askQuestion();
});

// Run init
init();
