"""FastAPI application — REST API for the outreach agent."""

import asyncio
import csv
import io
import uuid
from typing import Optional

import structlog
from fastapi import FastAPI, HTTPException, UploadFile, File, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .models import (
    StatsResponse, ProspectSummary, ProspectDetail, MessageResponse,
    MessageUpdate, OutreachRunRequest, OutreachRunResponse, JobStatusResponse,
)
from .deps import get_db, get_config, get_prospect_repo, get_message_repo

logger = structlog.get_logger()

app = FastAPI(title="Outreach Agent API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory job tracking
_jobs: dict[str, dict] = {}
_batch_ws: dict[str, list[WebSocket]] = {}


# ── Stats ──────────────────────────────────────────────────────────────────

@app.get("/api/stats", response_model=StatsResponse)
async def get_stats():
    db = get_db()
    conn = db.connect()

    total_prospects = conn.execute("SELECT COUNT(*) FROM prospects").fetchone()[0]
    total_messages = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    approved = conn.execute("SELECT COUNT(*) FROM messages WHERE status='approved'").fetchone()[0]

    avg_dm = conn.execute("SELECT AVG(dm_score) FROM messages WHERE dm_score IS NOT NULL").fetchone()[0]
    avg_email = conn.execute("SELECT AVG(email_score) FROM messages WHERE email_score IS NOT NULL").fetchone()[0]

    return StatsResponse(
        total_prospects=total_prospects,
        total_messages=total_messages,
        approved_messages=approved,
        avg_dm_score=round(avg_dm, 1) if avg_dm else None,
        avg_email_score=round(avg_email, 1) if avg_email else None,
    )


# ── Prospects ──────────────────────────────────────────────────────────────

@app.get("/api/prospects", response_model=list[ProspectSummary])
async def list_prospects(search: Optional[str] = None):
    db = get_db()
    conn = db.connect()

    query = """
        SELECT p.id, p.company_name, p.company_url, p.contact_name, p.created_at,
               m.id as msg_id, m.dm_score, m.email_score, m.status
        FROM prospects p
        LEFT JOIN messages m ON m.prospect_id = p.id
        WHERE m.id = (
            SELECT id FROM messages WHERE prospect_id = p.id ORDER BY created_at DESC LIMIT 1
        ) OR m.id IS NULL
    """
    if search:
        query = f"""
            SELECT p.id, p.company_name, p.company_url, p.contact_name, p.created_at,
                   m.id as msg_id, m.dm_score, m.email_score, m.status
            FROM prospects p
            LEFT JOIN messages m ON m.prospect_id = p.id
            AND m.id = (
                SELECT id FROM messages WHERE prospect_id = p.id ORDER BY created_at DESC LIMIT 1
            )
            WHERE p.company_name LIKE ?
            ORDER BY p.created_at DESC
        """
        rows = conn.execute(query, (f"%{search}%",)).fetchall()
    else:
        query = """
            SELECT p.id, p.company_name, p.company_url, p.contact_name, p.created_at,
                   m.id as msg_id, m.dm_score, m.email_score, m.status
            FROM prospects p
            LEFT JOIN messages m ON m.prospect_id = p.id
            AND m.id = (
                SELECT id FROM messages WHERE prospect_id = p.id ORDER BY created_at DESC LIMIT 1
            )
            ORDER BY p.created_at DESC
        """
        rows = conn.execute(query).fetchall()

    return [
        ProspectSummary(
            id=r["id"],
            company_name=r["company_name"],
            company_url=r["company_url"],
            contact_name=r["contact_name"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
            latest_message_id=r["msg_id"],
            latest_dm_score=r["dm_score"],
            latest_email_score=r["email_score"],
            latest_status=r["status"],
        )
        for r in rows
    ]


@app.get("/api/prospects/{prospect_id}", response_model=ProspectDetail)
async def get_prospect(prospect_id: int):
    db = get_db()
    conn = db.connect()

    row = conn.execute("SELECT * FROM prospects WHERE id = ?", (prospect_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Prospect not found")

    msg_rows = conn.execute(
        "SELECT * FROM messages WHERE prospect_id = ? ORDER BY created_at DESC",
        (prospect_id,),
    ).fetchall()

    messages = [
        MessageResponse(
            id=r["id"],
            prospect_id=r["prospect_id"],
            linkedin_dm=r["linkedin_dm"],
            cold_email_subject=r["cold_email_subject"],
            cold_email_body=r["cold_email_body"],
            project_used=r["project_used"],
            hook_used=r["hook_used"],
            dm_word_count=r["dm_word_count"] or 0,
            email_word_count=r["email_word_count"] or 0,
            dm_score=r["dm_score"],
            email_score=r["email_score"],
            status=r["status"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
        )
        for r in msg_rows
    ]

    return ProspectDetail(
        id=row["id"],
        company_name=row["company_name"],
        company_url=row["company_url"],
        contact_name=row["contact_name"],
        contact_role=row["contact_role"],
        notes=row["notes"],
        created_at=str(row["created_at"]) if row["created_at"] else None,
        messages=messages,
    )


# ── Messages ───────────────────────────────────────────────────────────────

@app.get("/api/messages", response_model=list[MessageResponse])
async def list_messages(status: Optional[str] = None):
    db = get_db()
    conn = db.connect()

    if status:
        rows = conn.execute(
            "SELECT * FROM messages WHERE status = ? ORDER BY created_at DESC", (status,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM messages ORDER BY created_at DESC").fetchall()

    return [
        MessageResponse(
            id=r["id"],
            prospect_id=r["prospect_id"],
            linkedin_dm=r["linkedin_dm"],
            cold_email_subject=r["cold_email_subject"],
            cold_email_body=r["cold_email_body"],
            project_used=r["project_used"],
            hook_used=r["hook_used"],
            dm_word_count=r["dm_word_count"] or 0,
            email_word_count=r["email_word_count"] or 0,
            dm_score=r["dm_score"],
            email_score=r["email_score"],
            status=r["status"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
        )
        for r in rows
    ]


@app.patch("/api/messages/{message_id}", response_model=MessageResponse)
async def update_message(message_id: int, update: MessageUpdate):
    db = get_db()
    conn = db.connect()

    row = conn.execute("SELECT * FROM messages WHERE id = ?", (message_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Message not found")

    updates = []
    params = []
    if update.linkedin_dm is not None:
        updates.append("linkedin_dm = ?")
        params.append(update.linkedin_dm)
    if update.cold_email_subject is not None:
        updates.append("cold_email_subject = ?")
        params.append(update.cold_email_subject)
    if update.cold_email_body is not None:
        updates.append("cold_email_body = ?")
        params.append(update.cold_email_body)
    if update.status is not None:
        updates.append("status = ?")
        params.append(update.status)

    if updates:
        params.append(message_id)
        conn.execute(f"UPDATE messages SET {', '.join(updates)} WHERE id = ?", params)
        conn.commit()

    row = conn.execute("SELECT * FROM messages WHERE id = ?", (message_id,)).fetchone()
    return MessageResponse(
        id=row["id"],
        prospect_id=row["prospect_id"],
        linkedin_dm=row["linkedin_dm"],
        cold_email_subject=row["cold_email_subject"],
        cold_email_body=row["cold_email_body"],
        project_used=row["project_used"],
        hook_used=row["hook_used"],
        dm_word_count=row["dm_word_count"] or 0,
        email_word_count=row["email_word_count"] or 0,
        dm_score=row["dm_score"],
        email_score=row["email_score"],
        status=row["status"],
        created_at=str(row["created_at"]) if row["created_at"] else None,
    )


@app.post("/api/messages/{message_id}/approve")
async def approve_message(message_id: int):
    return await _set_message_status(message_id, "approved")


@app.post("/api/messages/{message_id}/reject")
async def reject_message(message_id: int):
    return await _set_message_status(message_id, "rejected")


async def _set_message_status(message_id: int, status: str):
    db = get_db()
    conn = db.connect()
    row = conn.execute("SELECT * FROM messages WHERE id = ?", (message_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Message not found")
    conn.execute("UPDATE messages SET status = ? WHERE id = ?", (status, message_id))
    conn.commit()
    return {"ok": True, "message_id": message_id, "status": status}


# ── Outreach Run ───────────────────────────────────────────────────────────

@app.post("/api/outreach/run", response_model=OutreachRunResponse)
async def run_outreach(req: OutreachRunRequest):
    job_id = str(uuid.uuid4())[:8]
    _jobs[job_id] = {"status": "running", "stage": "starting"}

    asyncio.create_task(_run_outreach_job(job_id, req))

    return OutreachRunResponse(job_id=job_id, status="started")


async def _run_outreach_job(job_id: str, req: OutreachRunRequest):
    try:
        from ..models.prospect import Prospect
        from ..graph.workflow import OutreachWorkflow

        config = get_config()
        workflow = OutreachWorkflow(config)

        def on_stage(stage, state):
            _jobs[job_id]["stage"] = stage

        prospect = Prospect(
            company_name=req.company_name,
            company_url=req.company_url,
            contact_name=req.contact_name,
            contact_role=req.contact_role,
            notes=req.notes,
        )

        state = await workflow.run(prospect, on_stage_change=on_stage)

        if state.current_stage == "pending_review":
            # Save to DB
            prospect_repo = get_prospect_repo()
            message_repo = get_message_repo()

            prospect_id = prospect_repo.create(
                company_name=prospect.company_name,
                company_url=prospect.company_url,
                contact_name=prospect.contact_name,
                contact_role=prospect.contact_role,
                notes=prospect.notes,
            )

            message_id = message_repo.create(
                prospect_id=prospect_id,
                linkedin_dm=state.draft.linkedin_dm,
                cold_email_subject=state.draft.cold_email_subject,
                cold_email_body=state.draft.cold_email_body,
                project_used=state.selected_project,
                hook_used=state.hook,
                dm_word_count=state.draft.dm_word_count,
                email_word_count=state.draft.email_word_count,
                dm_score=state.verification.get("dm_score") if state.verification else None,
                email_score=state.verification.get("email_score") if state.verification else None,
                status="draft",
            )

            _jobs[job_id] = {
                "status": "completed",
                "stage": "done",
                "prospect_id": prospect_id,
                "message_id": message_id,
            }
        else:
            _jobs[job_id] = {
                "status": "failed",
                "stage": state.current_stage,
                "error": "; ".join(state.errors) if state.errors else "Unknown error",
            }

    except Exception as e:
        logger.error("outreach_job_failed", job_id=job_id, error=str(e))
        _jobs[job_id] = {"status": "failed", "stage": "error", "error": str(e)}


@app.get("/api/outreach/status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobStatusResponse(
        job_id=job_id,
        status=job.get("status", "unknown"),
        current_stage=job.get("stage"),
        error=job.get("error"),
        prospect_id=job.get("prospect_id"),
        message_id=job.get("message_id"),
    )


# ── Batch ──────────────────────────────────────────────────────────────────

@app.post("/api/outreach/batch")
async def run_batch(file: UploadFile = File(...)):
    content = await file.read()
    text = content.decode("utf-8")
    reader = csv.DictReader(io.StringIO(text))

    if "company_name" not in reader.fieldnames:
        raise HTTPException(status_code=400, detail="CSV must have 'company_name' column")

    batch_id = str(uuid.uuid4())[:8]
    _jobs[batch_id] = {
        "status": "running",
        "stage": "starting",
        "total": 0,
        "completed": 0,
        "failed": 0,
        "results": [],
    }

    rows = list(reader)
    _jobs[batch_id]["total"] = len(rows)

    asyncio.create_task(_run_batch_job(batch_id, rows))

    return {"batch_id": batch_id, "total": len(rows)}


async def _run_batch_job(batch_id: str, rows: list):
    from ..models.prospect import Prospect
    from ..graph.workflow import OutreachWorkflow

    config = get_config()
    workflow = OutreachWorkflow(config)
    prospect_repo = get_prospect_repo()
    message_repo = get_message_repo()

    for i, row in enumerate(rows):
        company = row.get("company_name", "").strip()
        if not company:
            continue

        _jobs[batch_id]["stage"] = f"Processing {company} ({i+1}/{len(rows)})"

        try:
            prospect = Prospect(
                company_name=company,
                company_url=row.get("company_url") or None,
                notes=row.get("notes") or None,
            )

            state = await workflow.run(prospect)

            if state.current_stage == "pending_review" and state.draft:
                prospect_id = prospect_repo.create(
                    company_name=company,
                    company_url=prospect.company_url,
                    notes=prospect.notes,
                )
                message_id = message_repo.create(
                    prospect_id=prospect_id,
                    linkedin_dm=state.draft.linkedin_dm,
                    cold_email_subject=state.draft.cold_email_subject,
                    cold_email_body=state.draft.cold_email_body,
                    project_used=state.selected_project,
                    hook_used=state.hook,
                    dm_word_count=state.draft.dm_word_count,
                    email_word_count=state.draft.email_word_count,
                    dm_score=state.verification.get("dm_score") if state.verification else None,
                    email_score=state.verification.get("email_score") if state.verification else None,
                    status="draft",
                )
                _jobs[batch_id]["completed"] += 1
                _jobs[batch_id]["results"].append({
                    "company": company,
                    "status": "ok",
                    "prospect_id": prospect_id,
                    "message_id": message_id,
                })
            else:
                _jobs[batch_id]["failed"] += 1
                _jobs[batch_id]["results"].append({
                    "company": company,
                    "status": "failed",
                    "error": "; ".join(state.errors) if state.errors else "Pipeline failed",
                })

        except Exception as e:
            _jobs[batch_id]["failed"] += 1
            _jobs[batch_id]["results"].append({
                "company": company,
                "status": "error",
                "error": str(e),
            })

        # Notify WebSocket clients
        if batch_id in _batch_ws:
            for ws in _batch_ws[batch_id]:
                try:
                    await ws.send_json({
                        "type": "progress",
                        "current": i + 1,
                        "total": len(rows),
                        "company": company,
                        "status": _jobs[batch_id]["results"][-1]["status"],
                    })
                except Exception:
                    pass

    _jobs[batch_id]["status"] = "completed"
    _jobs[batch_id]["stage"] = "done"

    if batch_id in _batch_ws:
        for ws in _batch_ws[batch_id]:
            try:
                await ws.send_json({"type": "complete", "results": _jobs[batch_id]["results"]})
            except Exception:
                pass


@app.websocket("/ws/batch/{batch_id}")
async def batch_ws(websocket: WebSocket, batch_id: str):
    await websocket.accept()
    if batch_id not in _batch_ws:
        _batch_ws[batch_id] = []
    _batch_ws[batch_id].append(websocket)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        _batch_ws[batch_id].remove(websocket)


# ── Library (File Explorer) ────────────────────────────────────────────────

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent

# Directories and files to show in the library
LIBRARY_INCLUDE = {
    "src/agents",
    "src/api",
    "src/cli/commands",
    "src/db",
    "src/graph",
    "src/llm",
    "src/models",
    "src/utils",
    "data/prompts",
    "tests",
}

LIBRARY_FILES = {
    "config.yaml",
    "pyproject.toml",
    ".env.example",
    ".gitignore",
    "companies.csv",
}

SKIP_DIRS = {"__pycache__", ".pytest_cache", "node_modules", ".git", "dist", "build", "egg-info"}
SKIP_EXTENSIONS = {".pyc", ".db", ".db-wal", ".db-shm", ".egg"}


def _build_tree(base: Path, rel: str = "") -> list[dict]:
    """Build a nested file tree structure."""
    items = []
    try:
        entries = sorted(base.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower()))
    except PermissionError:
        return items

    for entry in entries:
        if entry.name.startswith(".") and entry.name not in {".env.example", ".gitignore"}:
            continue
        if entry.name in SKIP_DIRS:
            continue
        if entry.suffix in SKIP_EXTENSIONS:
            continue

        rel_path = f"{rel}/{entry.name}" if rel else entry.name

        if entry.is_dir():
            children = _build_tree(entry, rel_path)
            if children:
                items.append({
                    "name": entry.name,
                    "path": rel_path,
                    "type": "directory",
                    "children": children,
                })
        else:
            size = entry.stat().st_size
            items.append({
                "name": entry.name,
                "path": rel_path,
                "type": "file",
                "size": size,
                "extension": entry.suffix,
            })

    return items


def _get_language(ext: str) -> str:
    """Map file extension to language name for syntax hints."""
    return {
        ".py": "python",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".js": "javascript",
        ".jsx": "javascript",
        ".json": "json",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".toml": "toml",
        ".html": "html",
        ".css": "css",
        ".jinja2": "jinja2",
        ".md": "markdown",
        ".csv": "csv",
        ".sh": "bash",
    }.get(ext, "text")


@app.get("/api/library/tree")
async def get_library_tree():
    """Get the project file tree."""
    tree = []

    # Add root-level files
    for fname in LIBRARY_FILES:
        fpath = PROJECT_ROOT / fname
        if fpath.exists():
            tree.append({
                "name": fname,
                "path": fname,
                "type": "file",
                "size": fpath.stat().st_size,
                "extension": fpath.suffix,
            })

    # Add directories
    for dir_path in sorted(LIBRARY_INCLUDE):
        full_path = PROJECT_ROOT / dir_path
        if full_path.exists() and full_path.is_dir():
            children = _build_tree(full_path, dir_path)
            if children:
                tree.append({
                    "name": dir_path.split("/")[-1],
                    "path": dir_path,
                    "type": "directory",
                    "children": children,
                })

    return {"tree": tree, "root": str(PROJECT_ROOT)}


@app.get("/api/library/file")
async def read_library_file(path: str):
    """Read a file's content from the project."""
    # Security: resolve and check it's under project root
    try:
        resolved = (PROJECT_ROOT / path).resolve()
        if not str(resolved).startswith(str(PROJECT_ROOT.resolve())):
            raise HTTPException(status_code=403, detail="Access denied")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid path")

    if not resolved.exists():
        raise HTTPException(status_code=404, detail="File not found")
    if not resolved.is_file():
        raise HTTPException(status_code=400, detail="Not a file")

    # Skip large files
    size = resolved.stat().st_size
    if size > 100_000:  # 100KB limit
        raise HTTPException(status_code=400, detail="File too large")

    try:
        content = resolved.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Binary file")

    lines = content.split("\n")
    language = _get_language(resolved.suffix)

    # Generate a brief description based on file path and content
    description = _describe_file(path, content)

    return {
        "path": path,
        "name": resolved.name,
        "content": content,
        "lines": len(lines),
        "size": size,
        "language": language,
        "description": description,
    }


def _describe_file(path: str, content: str) -> str:
    """Generate a short description of what a file does."""
    desc_map = {
        "config.yaml": "Application configuration — LLM provider, user profile, outreach rules, banned phrases",
        "pyproject.toml": "Python package config — dependencies, CLI entry point, build system",
        ".env.example": "Environment variable template — API keys for Groq, Anthropic, Tavily, Bytez",
        ".gitignore": "Git ignore rules — blocks .env, __pycache__, database files",
        "companies.csv": "Batch outreach target list — 15 companies with URLs and notes",
        "src/main.py": "CLI entry point — Typer app with run, batch, review, history, config, portfolio commands",
        "src/agents/base.py": "Base agent class — shared LLM call logic (call_llm, call_llm_json)",
        "src/agents/research.py": "Research agent — web search + LLM synthesis into structured company profile",
        "src/agents/mapper.py": "Mapper agent — selects best project (CampusSync/Credifi/MediAssistAi) and generates technical hook",
        "src/agents/writer.py": "Writer agent — generates LinkedIn DM (120 words) and cold email (200 words)",
        "src/agents/verifier.py": "Verifier agent — dual-phase quality check: rule-based + LLM scoring (0-100)",
        "src/llm/client.py": "LLM client — Anthropic SDK + OpenAI-compatible (Groq/Bytez/Ollama) with retry and cost tracking",
        "src/llm/prompts.py": "Prompt manager — loads Jinja2 templates from data/prompts/",
        "src/models/prospect.py": "Prospect model — company_name, URL, contact info, notes",
        "src/models/message.py": "MessageDraft model — LinkedIn DM, email, word counts, auto-computed",
        "src/models/research.py": "ResearchResult model — 18+ fields: founders, signals, tech stack, quality",
        "src/models/state.py": "OutreachState model — shared workflow state flowing through pipeline",
        "src/models/campaign.py": "Campaign model — batch tracking with status enum",
        "src/db/database.py": "SQLite database — schema DDL, connection manager, 6 tables",
        "src/db/repositories.py": "Repositories — CRUD for prospects, messages, campaigns, portfolio, research cache",
        "src/graph/workflow.py": "Pipeline orchestrator — research → map → write → verify loop → human review",
        "src/utils/config.py": "Config loader — YAML + .env into Pydantic models (AppConfig, LLMConfig, UserConfig)",
        "src/utils/web_search.py": "Web search — Tavily primary, DuckDuckGo fallback, 5 search functions",
        "src/utils/text.py": "Text utilities — word count, truncation, banned phrase detection",
        "src/utils/validators.py": "Message validators — rule-based checks: word count, I-opener, bullets, banned phrases",
        "src/api/app.py": "FastAPI REST API — 14 endpoints for prospects, messages, outreach, batch, library",
        "src/api/models.py": "API models — Pydantic request/response schemas",
        "src/api/deps.py": "API dependencies — database and config singleton injection",
        "data/prompts/research_system.jinja2": "Research system prompt — instructs LLM to extract structured company facts as JSON",
        "data/prompts/research_user.jinja2": "Research user prompt — provides web search results for analysis",
        "data/prompts/mapper_system.jinja2": "Mapper system prompt — 3 project definitions, selection rules, hook quality criteria",
        "data/prompts/mapper_user.jinja2": "Mapper user prompt — company research data for project matching",
        "data/prompts/writer_system.jinja2": "Writer system prompt — message rules, banned words, self-check, direction (Ganesh → Company)",
        "data/prompts/writer_user.jinja2": "Writer user prompt — company context + verifier feedback for rewrites",
        "data/prompts/verifier_system.jinja2": "Verifier system prompt — 12 critical failure conditions, scoring rubric (0-100)",
        "data/prompts/verifier_user.jinja2": "Verifier user prompt — messages to verify with real signals for cross-referencing",
        "tests/test_models.py": "Model tests — prospect creation, message word counts, research parsing",
        "tests/test_text.py": "Text utility tests — word count, truncation, banned phrases, I-opener",
        "tests/test_verifier.py": "Validator tests — DM/email pass/fail checks",
    }
    return desc_map.get(path, "")
