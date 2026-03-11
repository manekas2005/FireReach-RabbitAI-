"""
FireReach – FastAPI Application Entry Point

POST /run-fire-reach  → runs the autonomous FireReach agent pipeline
GET  /health          → health check
"""

import logging
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from schemas import FireReachRequest, FireReachResponse
from agent import run_agent

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
)
logger = logging.getLogger("firereach.main")

app = FastAPI(
    title="FireReach – Autonomous Outreach Engine",
    description=(
        "Agentic AI pipeline: Signal Capture → Research → Personalised Email Delivery"
    ),
    version="1.0.0",
)

# ── CORS ─────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Routes ───────────────────────────────────────────────────────────────────

@app.get("/health", tags=["utility"])
async def health_check():
    return {"status": "ok", "service": "FireReach"}


@app.post("/run-fire-reach", response_model=FireReachResponse, tags=["agent"])
async def run_fire_reach(request: FireReachRequest):
    """
    Kick off the autonomous FireReach pipeline for the provided ICP + target.

    The agent will:
    1. Harvest live company signals (tool_signal_harvester)
    2. Generate an account brief (tool_research_analyst)
    3. Write & send a personalised outreach email (tool_outreach_automated_sender)
    """
    # ── Validate required env vars ────────────────────────────────────────────
    required_vars = ["GROQ_API_KEY", "TAVILY_API_KEY", "RESEND_API_KEY", "RESEND_FROM_EMAIL"]
    missing = [v for v in required_vars if not os.getenv(v)]
    if missing:
        raise HTTPException(
            status_code=500,
            detail=f"Missing environment variables: {', '.join(missing)}. "
                   "Please check your .env file.",
        )

    logger.info(
        "FireReach pipeline started | company=%s | email=%s",
        request.company,
        request.email,
    )

    try:
        result = run_agent(
            icp=request.icp,
            company=request.company,
            email=request.email,
        )
    except Exception as exc:
        logger.exception("Agent pipeline failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))

    logger.info(
        "FireReach pipeline complete | email_sent=%s | subject=%s",
        result["email_sent"],
        result.get("email_subject"),
    )

    return FireReachResponse(**result)
