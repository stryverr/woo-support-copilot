"""
WooCommerce Support Copilot — API Server

Run with:
    python server.py
    # or
    uvicorn server:app --reload
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from analyzer import analyze_message
from config import settings

app = FastAPI(
    title="WooCommerce Support Copilot",
    description="AI-powered triage tool for WooCommerce Happiness Engineers",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    message: str


class HealthResponse(BaseModel):
    status: str
    provider: str
    model: str


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check — also reports which LLM provider is active."""
    model = (
        settings.ANTHROPIC_MODEL
        if settings.LLM_PROVIDER == "anthropic"
        else settings.OLLAMA_MODEL
    )
    return {
        "status": "ok",
        "provider": settings.LLM_PROVIDER,
        "model": model,
    }


@app.post("/api/analyze")
async def analyze(req: AnalyzeRequest):
    """
    Analyze a customer support message.
    Returns classification, diagnostic steps, draft response, and sources.
    """
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    try:
        result = await analyze_message(req.message)
        return result
    except ConnectionError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.HOST, port=settings.PORT)
