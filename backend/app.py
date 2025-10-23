
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import uuid
import json
from chatbot import workflow, retrieve
from langchain_core.messages import HumanMessage

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------- Data Models ----------------------
class ChatRequest(BaseModel):
    thread_id: str | None = None
    message: str

# ---------------------- Utility Functions ----------------------
def generate_id():
    return str(uuid.uuid4())

# ---------------------- API Endpoints ----------------------
@app.get("/")
def home():
    return {"message": "Chatbot FastAPI backend running successfully!"}


@app.get("/threads")
def get_threads():
    """Return all saved thread IDs."""
    try:
        threads = retrieve()
        return {"threads": threads}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/new_thread")
def new_thread():
    """Create and return a new chat thread ID."""
    new_id = generate_id()
    return {"thread_id": new_id}


@app.get("/conversation/{thread_id}")
def load_conversation(thread_id: str):
    """Load all messages for a given thread."""
    try:
        state = workflow.get_state(config={"configurable": {"thread_id": thread_id}})
        messages = state.values.get("messages", [])
        formatted = []
        for msg in messages:
            role = "user" if isinstance(msg, HumanMessage) else "assistant"
            formatted.append({"role": role, "content": msg.content})
        return {"messages": formatted}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat")
def chat(req: ChatRequest):
    """Handle chat messages and return bot response (non-streaming)."""
    try:
        thread_id = req.thread_id or generate_id()
        config = {"configurable": {"thread_id": thread_id}}

        stream = workflow.stream(
            {"messages": HumanMessage(content=req.message)},
            config=config,
            stream_mode="messages"
        )

        ai_response = ""
        for message_chunk, _ in stream:
            ai_response += message_chunk.content

        return {
            "thread_id": thread_id,
            "user_message": req.message,
            "assistant_response": ai_response
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/chat_stream")
def chat_stream(thread_id: str = Query(None), message: str = Query(...)):
    """Stream chatbot responses in real-time using Server-Sent Events (SSE)."""
    try:
        thread_id = thread_id or generate_id()
        config = {"configurable": {"thread_id": thread_id}}

        def event_generator():
            stream = workflow.stream(
                {"messages": HumanMessage(content=message)},
                config=config,
                stream_mode="messages"
            )
            for message_chunk, _ in stream:
                
                yield f"data: {json.dumps({'chunk': message_chunk.content})}\n\n"

        return StreamingResponse(event_generator(), media_type="text/event-stream")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
