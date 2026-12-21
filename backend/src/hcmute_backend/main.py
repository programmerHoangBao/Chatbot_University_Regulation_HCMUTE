"""Minimal FastAPI application entry point."""

from fastapi import FastAPI

app = FastAPI(title="HCMUTE Regulations Chatbot API", version="0.1.0")


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    """Report that the API process is responding."""
    return {"status": "ok"}
