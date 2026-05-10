"""
FastAPI application: expose pipeline qua HTTP endpoint.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.agent.orchestrator import BankingAgent
from app.core.schemas import AgentResponse, CustomerRequest
from app.core.settings import settings

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("banking-agentic")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Banking Agentic Workflow",
        version="1.0.0",
        description=(
            "Multi-node agentic workflow for banking customer support. "
            "Pipeline: Intent → Priority → Policy → Draft → Validation → Router."
        ),
    )

    # CORS thoải mái cho dev (nếu test bằng client web)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Khởi tạo 1 agent cho toàn bộ vòng đời server
    agent = BankingAgent()

    @app.get("/health")
    def health():
        return {
            "status": "ok",
            "ollama_url": settings.ollama_base_url,
            "ollama_model": settings.ollama_model,
            "intent_mode": settings.intent_mode,
            "intent_server_url": settings.intent_server_url
            if settings.intent_mode == "remote"
            else None,
        }

    @app.post("/process", response_model=AgentResponse)
    def process(req: CustomerRequest):
        if not req.message or not req.message.strip():
            raise HTTPException(status_code=400, detail="message must not be empty")
        try:
            return agent.run(req.message.strip())
        except Exception as e:
            logger.exception("Pipeline failed: %s", e)
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/examples", response_model=List[CustomerRequest])
    def examples():
        path = Path(__file__).resolve().parents[1] / "examples" / "sample_requests.json"
        if not path.exists():
            return []
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [CustomerRequest(**x) for x in data]

    return app


app = create_app()
