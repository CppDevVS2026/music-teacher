"""FastAPI chat endpoint for the music teacher."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .azure_client import DEPLOYMENT, get_client
from .curriculum import analyse_piece, next_concept
from .memory import (
    create_session,
    get_curriculum_state,
    get_history,
    get_session,
    save_message,
    update_concept_status,
)
from .persona import build_system_prompt

app = FastAPI(title="Music Teacher")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve the frontend directory at /app
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
if FRONTEND_DIR.is_dir():
    app.mount("/app", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------


class StartRequest(BaseModel):
    student_name: str
    piece_title: str


class StartResponse(BaseModel):
    session_id: str
    piece_analysis: dict[str, Any]


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    reply: str


class ConceptStatus(BaseModel):
    concept_id: str
    name: str
    description: str
    bar_reference: str
    status: str


class ProgressResponse(BaseModel):
    concepts: list[ConceptStatus]
    next_concept_id: str | None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.post("/session/start", response_model=StartResponse)
def start_session(req: StartRequest):
    """Create a session, run piece analysis, return concept map."""
    analysis = analyse_piece(req.piece_title)
    session_id = create_session(req.student_name, req.piece_title, analysis)

    # Generate an opening message from the teacher
    system_prompt = build_system_prompt(req.student_name, req.piece_title, analysis)
    client = get_client()
    opening = client.chat.completions.create(
        model=DEPLOYMENT,
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"Hi Leo, I'm {req.student_name}. "
                    f'I want to learn everything inside "{req.piece_title}". '
                    "Where do we start?"
                ),
            },
        ],
        temperature=0.7,
        max_tokens=1024,
    )
    opening_text = opening.choices[0].message.content or ""
    save_message(session_id, "user", f"[session started — piece: {req.piece_title}]")
    save_message(session_id, "assistant", opening_text)

    # Mark the first concept as introduced
    suggested = analysis.get("suggested_order", [])
    if suggested:
        update_concept_status(session_id, suggested[0], "introduced")

    return StartResponse(session_id=session_id, piece_analysis=analysis)


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    """Continue the conversation for an existing session."""
    session = get_session(req.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    save_message(req.session_id, "user", req.message)

    history = get_history(req.session_id)
    progress = get_curriculum_state(req.session_id)
    system_prompt = build_system_prompt(
        session["student_name"],
        session["piece_title"],
        session["piece_analysis"],
    )

    # Append curriculum progress context
    progress_summary = ", ".join(
        f"{cid}: {status}" for cid, status in progress.items()
    )
    curriculum_note = (
        f"\n\n[Curriculum progress: {progress_summary}]\n"
        f"[Next concept to teach: {next_concept(session['piece_analysis'].get('suggested_order', []), progress)}]"
    )

    messages: list[dict[str, str]] = [
        {"role": "system", "content": system_prompt + curriculum_note},
    ]
    messages.extend(history)

    client = get_client()
    response = client.chat.completions.create(
        model=DEPLOYMENT,
        messages=messages,
        temperature=0.7,
        max_tokens=1024,
    )
    reply = response.choices[0].message.content or ""
    save_message(req.session_id, "assistant", reply)

    return ChatResponse(reply=reply)


@app.get("/session/{session_id}/progress", response_model=ProgressResponse)
def get_progress(session_id: str):
    """Return concept map with current statuses."""
    session = get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    progress = get_curriculum_state(session_id)
    analysis = session["piece_analysis"]
    concepts_out: list[ConceptStatus] = []
    for c in analysis.get("concepts", []):
        concepts_out.append(
            ConceptStatus(
                concept_id=c["id"],
                name=c["name"],
                description=c["description"],
                bar_reference=c.get("bar_reference", ""),
                status=progress.get(c["id"], "pending"),
            )
        )

    suggested = analysis.get("suggested_order", [])
    return ProgressResponse(
        concepts=concepts_out,
        next_concept_id=next_concept(suggested, progress),
    )
