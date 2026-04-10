from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import traceback

from app.agent_service import run_agent_pipeline

app = FastAPI(title="Splunk Saved Search Audit Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RunResponse(BaseModel):
    success: bool
    message: str
    data: dict | None = None
    error: str | None = None


@app.get("/api/health")
def health():
    return {"success": True, "message": "API is up"}


@app.post("/api/agent/run", response_model=RunResponse)
def run_agent():
    try:
        result = run_agent_pipeline()
        return RunResponse(
            success=True,
            message=result.get("message", "Audit completed successfully"),
            data=result,
        )
    except Exception as e:
        return RunResponse(
            success=False,
            message="Failed to run audit",
            error=f"{str(e)}\n{traceback.format_exc()}",
        )