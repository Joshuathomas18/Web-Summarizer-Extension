# Stateful Web Summarizer Agent 🚀

A modern Chrome Extension powered by a stateful multi-agent LangGraph workflow. It automatically summarizes webpages, caches insights, suggests contextual follow-up topics, and supports direct Q&A about the page's contents.

## Key Features

- **Multi-Agent Orchestration**: Uses LangGraph to coordinate an Analyst, Writer, Critiquer (QA), and Recommender in a loop.
- **State Persistence (Caching)**: Uses LangGraph checkpointers to automatically detect if a website has been summarized before. Re-visiting loads cached briefs instantly.
- **Dynamic Recommended Topics**: Suggests 2–3 key topics to explore for further learning based on page context.
- **Contextual Q&A**: Let users ask custom questions about the webpage, answered dynamically by the agent from the cached context.
- **Premium UI/UX**: Designed with sleek dark mode, glowing accents, glassmorphic headers, responsive spacing, and fluid status animations.

## Tech Stack

- **Backend**: FastAPI (Python), LangGraph, LangChain (Google GenAI integration)
- **Model**: `gemini-2.0-flash-lite` (optimally configured for high quota availability on the free tier)
- **Frontend**: Chrome Extension (Manifest V3, Vanilla HTML5/CSS3, JavaScript)

## Setup & Running

### 1. Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd "Web summarizer agent"
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # On Windows (PowerShell):
   .\venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create a `.env` file in the root folder with your Gemini API key:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```
5. Start the API server:
   ```bash
   python main.py
   ```

### 2. Frontend Setup (Chrome Extension)

1. Open Google Chrome and go to `chrome://extensions/`.
2. Toggle on **Developer mode** (top right).
3. Click **Load unpacked** (top left).
4. Select the `agent-summarizer-extension` folder.
5. Pin the extension for quick access!

## Usage

1. Open any webpage (e.g. news article or Wikipedia page) and open the **Stateful Web Summarizer** extension.
2. Click **Summarize Page**. The multi-agent pipeline will run, streaming the summary.
3. Once completed, recommended topics will appear as interactive pills. Click any topic to automatically ask the Q&A agent.
4. Type any custom question about the page in the input box to get instant answers.
5. Close and reopen the extension. It will load instantly from the cache!
