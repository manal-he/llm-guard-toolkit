from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: str
    modules: dict


class FullAnalysisRequest(BaseModel):
    """Requete pour une analyse complete (tous les modules)."""

    text: str = Field(..., min_length=1, max_length=50000)
    language: str = Field(default="en")
    check_injection: bool = Field(default=True)
    check_pii: bool = Field(default=True)
    redact_pii: bool = Field(default=True)


class FullAnalysisResponse(BaseModel):
    """Reponse d'analyse complete."""

    injection_result: Optional[dict] = None
    pii_result: Optional[dict] = None
    redacted_text: Optional[str] = None
    risk_level: str
    is_safe: bool
    processing_time_ms: float
