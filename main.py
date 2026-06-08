from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.responses import StreamingResponse
import hashlib
from langchain_core.messages import HumanMessage, SystemMessage
from graph import graph, agents_instance

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SummarizeRequest(BaseModel):
    text: str
    url: str

class QARequest(BaseModel):
    url: str
    question: str

def get_thread_id(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()

async def event_stream_generator(raw_web_text: str, url: str, config: dict):
    """
    Leverages LangGraph's astream_events API. 
    Intercepts individual token updates matching our targeted LLM writer node.
    """
    initial_state = {
        "source_text": raw_web_text,
        "iteration_count": 0,
        "url": url,
        "recommendations": []
    }
    
    # Using v2 token-level event tracing engine
    async for event in graph.astream_events(initial_state, config=config, version="v2"):
        kind = event["event"]
        tags = event.get("tags", [])
        
        # Capture raw LLM tokens strictly when emitted by the writer node
        if kind == "on_chat_model_stream" and "writer_llm_stream" in tags:
            chunk = event["data"]["chunk"]
            if chunk.content:
                yield chunk.content

@app.get("/check_cache")
async def check_cache(url: str):
    thread_id = get_thread_id(url)
    config = {"configurable": {"thread_id": thread_id}}
    state = await graph.aget_state(config)
    if state and state.values and state.values.get("summary"):
        return {
            "cached": True,
            "summary": state.values.get("summary"),
            "recommendations": state.values.get("recommendations", [])
        }
    return {"cached": False}

@app.post("/summarize_stream_status")
async def summarize_endpoint(request: SummarizeRequest):
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Provided text payload is empty.")
    
    thread_id = get_thread_id(request.url)
    config = {"configurable": {"thread_id": thread_id}}
    
    return StreamingResponse(
        event_stream_generator(request.text, request.url, config),
        media_type="text/event-stream"
    )

@app.post("/qa")
async def qa_endpoint(request: QARequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question is empty.")
        
    thread_id = get_thread_id(request.url)
    config = {"configurable": {"thread_id": thread_id}}
    state = await graph.aget_state(config)
    
    if not state or not state.values or not state.values.get("summary"):
        raise HTTPException(status_code=404, detail="No summary cached for this URL. Please summarize first.")
    
    source_text = state.values.get("source_text", "")
    summary = state.values.get("summary", "")
    
    llm = agents_instance.llm
    
    prompt = [
        SystemMessage(content=(
            "You are a helpful assistant. Answer the user's question about the webpage contents. "
            "First, determine if the question can be answered strictly using the provided webpage context "
            "(summary or source text) or if it requires broader general knowledge outside of it. "
            "\n\n"
            "Rules:\n"
            "1. If the answer is found in the webpage context, answer it directly and objectively.\n"
            "2. If the answer goes beyond the webpage context, answer it using your general knowledge, "
            "but start your response with a warning note: '*[Note: This answer goes beyond the webpage content]*'.\n"
            "Keep the answer concise, accurate, and easy to read. Use Markdown formatting where appropriate."
        )),
        HumanMessage(content=f"Summary:\n{summary}\n\nSource Text:\n{source_text[:12000]}\n\nQuestion: {request.question}")
    ]
    
    response = await llm.ainvoke(prompt)
    return {"answer": response.content}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=7864)

