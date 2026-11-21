"""Salesforce Buddy backend.

Run from the backend folder:  uvicorn app.main:app --reload --port 8000
Interactive API docs:         http://localhost:8000/docs
"""
from datetime import date
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import jira, llm, tips
from .config import settings
from .prompts import BUDDY_SYSTEM_PROMPT, STORY_EXPLAIN_PROMPT

MAX_HISTORY_MESSAGES = 20  # how much of the conversation is sent to the model

app = FastAPI(title="Salesforce Buddy API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=200)


class ChatResponse(BaseModel):
    reply: str


class ExplainRequest(BaseModel):
    summary: str = Field(default="", max_length=500)
    description: str = Field(min_length=1, max_length=20000)


def _explain(key: str, summary: str, description: str, issue_type: str, status: str) -> str:
    prompt = STORY_EXPLAIN_PROMPT.format(
        key=key,
        summary=summary or "(no title)",
        issue_type=issue_type or "Unknown",
        status=status or "Unknown",
        description=(description or "(no description provided)")[:6000],
    )
    return llm.generate([{"role": "user", "text": prompt}])


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "llm_configured": bool(settings.anthropic_api_key),
        "model": settings.claude_model,
        "jira_configured": jira.is_configured(),
    }


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    if req.messages[-1].role != "user":
        raise HTTPException(400, "The last message must come from the user.")

    history = [m.model_dump() for m in req.messages[-MAX_HISTORY_MESSAGES:]]
    while history and history[0]["role"] != "user":  # the model expects a user turn first
        history.pop(0)

    try:
        reply = llm.generate(history, system_prompt=BUDDY_SYSTEM_PROMPT)
    except llm.LLMError as exc:
        raise HTTPException(exc.status, str(exc)) from exc
    return ChatResponse(reply=reply)


@app.get("/api/tip")
def tip(offset: int = Query(0, ge=0, le=50)) -> dict:
    """offset=0 returns the tip of the day (same for everyone, all day)."""
    try:
        return tips.get_tip(date.today(), offset)
    except llm.LLMError as exc:
        raise HTTPException(exc.status, str(exc)) from exc


@app.get("/api/stories/{key}")
def story(key: str, explain: bool = True) -> dict:
    try:
        data = jira.get_story(key)
    except jira.JiraError as exc:
        raise HTTPException(exc.status, str(exc)) from exc

    data["explanation"] = None
    if explain:
        try:
            data["explanation"] = _explain(
                data["key"], data["summary"], data["description"], data["issue_type"], data["status"]
            )
        except llm.LLMError:
            pass  # the raw story is still useful without the explanation
    return data


@app.post("/api/stories/explain")
def explain_pasted_story(req: ExplainRequest) -> dict:
    """Explain a story pasted by the user, for when Jira is not connected."""
    if not req.description.strip():
        raise HTTPException(400, "Paste the story description first.")
    try:
        text = _explain("(pasted)", req.summary.strip(), req.description.strip(), "Story", "Unknown")
    except llm.LLMError as exc:
        raise HTTPException(exc.status, str(exc)) from exc
    return {"explanation": text}
