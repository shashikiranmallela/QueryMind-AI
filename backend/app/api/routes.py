import uuid
from fastapi import APIRouter, UploadFile, File, Header, HTTPException
from ..llm import creds
from ..dashboard import build
from ..config import settings
from ..database import registry, read_upload
from ..agents.graph import run_agent
from ..memory import Memory

router = APIRouter()
memory = Memory()

@router.get("/health")
def health():
    return {"status": "ok", "name": settings.app_name}

@router.post("/connections")
def create_connection(payload: dict):
    try:
        return registry.connect_url(payload.get("name", "Database"), payload["database_url"])
    except Exception as exc:
        raise HTTPException(400, f"Could not connect: {exc}")

@router.post("/connections/upload")
async def upload_files(files: list[UploadFile] = File(...)):
    frames, total = {}, 0
    for file in files:
        raw = await file.read()
        total += len(raw)
        if total > settings.max_upload_mb * 1024 * 1024:
            raise HTTPException(413, "Upload exceeds configured size limit.")
        try:
            frames[file.filename or "uploaded.csv"] = read_upload(file.filename or "uploaded.csv", raw)
        except Exception as exc:
            raise HTTPException(400, f"Could not read {file.filename}: {exc}")
    try:
        return registry.connect_frames("Uploaded files", frames)
    except Exception as exc:
        raise HTTPException(400, f"Could not load files: {exc}")

@router.get("/connections/{cid}/schema")
def get_schema(cid: str):
    try:
        return {"schema": registry.schema(cid), "tables": registry.describe(cid)["tables"]}
    except KeyError as exc:
        raise HTTPException(404, str(exc))

@router.delete("/connections/{cid}")
def delete_connection(cid: str):
    registry.close(cid)
    return {"deleted": True}

@router.get("/connections/{cid}/dashboard")
def dashboard(cid: str, table: str = "", category: str = "", start: str = "", end: str = ""):
    try:
        return build(cid, table, category, start, end)
    except KeyError as exc:
        raise HTTPException(404, str(exc))
    except Exception as exc:
        raise HTTPException(400, f"Could not build dashboard: {exc}")

@router.post("/query")
def query(payload: dict, x_llm_provider: str = Header(""), x_llm_key: str = Header("")):
    creds.set((x_llm_provider, x_llm_key))
    cid = payload.get("connection_id")
    question = payload.get("question", "").strip()
    if not cid or len(question) < 2:
        raise HTTPException(400, "connection_id and a question are required.")
    try:
        registry.get(cid)
        conv_id = payload.get("conversation_id") or str(uuid.uuid4())
        history = memory.history(conv_id)
        result = run_agent(question, cid, history)
        df = result["dataframe"]
        rows = df.head(settings.max_result_rows).astype(object).where(df.notna(), None).to_dict(orient="records")
        memory.add(conv_id, question, result["sql"], result["answer"])
        return {"conversation_id": conv_id, "answer": result["answer"], "sql": result["sql"],
                "columns": list(df.columns), "rows": rows, "row_count": len(df),
                "chart": result["chart"], "insights": result["insights"], "trace": result["trace"]}
    except KeyError as exc:
        raise HTTPException(404, str(exc))
    except Exception as exc:
        raise HTTPException(500, f"Query failed: {exc}")
