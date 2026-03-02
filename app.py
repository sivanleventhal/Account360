# app.py
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional
import uuid, os, shutil
from customer360 import generate_customer360_option_a  # your function
from pathlib import Path

app = FastAPI(title="Customer360 Generator")

# where reports will be written (ensure writable)
OUTPUT_ROOT = os.environ.get("OUTPUT_ROOT", "/mnt/data/output_customer360")
Path(OUTPUT_ROOT).mkdir(parents=True, exist_ok=True)

class GenerateRequest(BaseModel):
    user_input: str
    executive_gm: Optional[str] = ""
    request_id: Optional[str] = None

class GenerateResponse(BaseModel):
    request_id: str
    status: str
    message: Optional[str] = None
    report_path: Optional[str] = None

# Simple in-memory job store (for prototype). For prod use redis/RDS/etc.
JOB_STORE = {}  # request_id -> {status, result}

def background_generate(payload: GenerateRequest, request_id: str):
    try:
        res = generate_customer360_option_a(
            excel_path=os.environ.get("EXCEL_PATH", "Account 360.xlsx"),
            user_input=payload.user_input,
            executive_gm=payload.executive_gm,
            output_root=OUTPUT_ROOT
        )
        JOB_STORE[request_id]["status"] = "finished"
        JOB_STORE[request_id]["result"] = res
    except Exception as e:
        JOB_STORE[request_id]["status"] = "failed"
        JOB_STORE[request_id]["result"] = {"error": str(e)}

@app.post("/generate", response_model=GenerateResponse)
def generate(payload: GenerateRequest, background_tasks: BackgroundTasks):
    # validation
    if not payload.user_input or not payload.user_input.strip():
        raise HTTPException(status_code=400, detail="user_input is required")

    request_id = payload.request_id or str(uuid.uuid4())
    JOB_STORE[request_id] = {"status": "queued", "result": None}
    # run generation in background thread/process (do NOT block request)
    background_tasks.add_task(background_generate, payload, request_id)

    return GenerateResponse(request_id=request_id, status="queued", message="Generation started")

@app.get("/status/{request_id}", response_model=GenerateResponse)
def status(request_id: str):
    data = JOB_STORE.get(request_id)
    if not data:
        raise HTTPException(status_code=404, detail="request_id not found")
    res = data.get("result") or {}
    rpath = res.get("report_path")
    status = data["status"]
    return GenerateResponse(request_id=request_id, status=status, message=None, report_path=rpath)