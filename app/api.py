"""FastAPI app for uploads and call inspection."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile

from app.database import init_db, ping_database
from app.pipeline import process_call


app = FastAPI(title="FitNova Sales Intelligence")
UPLOAD_DIR = Path("uploads")


@app.on_event("startup")
def startup() -> None:
    UPLOAD_DIR.mkdir(exist_ok=True)
    init_db()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "database": ping_database()}


@app.post("/upload")
async def upload_audio(file: UploadFile = File(...)) -> dict:
    if not file.filename:
        raise HTTPException(status_code=400, detail="missing file name")
    path = UPLOAD_DIR / file.filename
    path.write_bytes(await file.read())
    return {"file_name": file.filename, "audio_path": str(path)}


@app.post("/analyze")
def analyze_call(audio_path: str) -> dict:
    try:
        return process_call(audio_path).model_dump()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/calls")
def list_calls() -> list[dict]:
    return []


@app.get("/calls/{call_id}")
def get_call(call_id: str) -> dict:
    return {"call_id": call_id}


@app.get("/dashboard")
def dashboard() -> dict:
    return {"message": "dashboard endpoint"}


@app.post("/feedback")
def feedback() -> dict:
    return {"message": "feedback received"}


if __name__ == "__main__":
    print("api_ok")