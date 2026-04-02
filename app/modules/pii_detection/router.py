from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional

from app.modules.pii_detection.detector import PIIDetector
from app.modules.pii_detection.redactor import PIIRedactor

router = APIRouter(prefix="/api/v1/pii", tags=["PII Detection"])


class PIIDetectRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=50000, description="Texte a analyser")
    language: str = Field(default="en", description="Langue du texte (en, fr)")


class PIIRedactRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=50000, description="Texte a masquer")
    language: str = Field(default="en", description="Langue du texte")
    strategy: str = Field(
        default="replace",
        description="Strategie de masquage: replace, mask, hash",
    )
    entities: Optional[list[str]] = Field(
        default=None, description="Types d'entites a masquer (None = toutes)"
    )


class PIIDetectResponse(BaseModel):
    has_pii: bool
    entity_count: int
    entity_types: list[str]
    risk_score: float
    entities: list[dict]


class PIIRedactResponse(BaseModel):
    original_text: str
    redacted_text: str
    entities_found: list[dict]
    entity_count: int


@router.post("/detect", response_model=PIIDetectResponse)
async def detect_pii(request: PIIDetectRequest):
    """Detecte les PII dans un texte."""
    detector = PIIDetector()
    result = detector.detect(request.text, language=request.language)

    return PIIDetectResponse(
        has_pii=result.has_pii,
        entity_count=result.entity_count,
        entity_types=result.entity_types,
        risk_score=result.risk_score,
        entities=[
            {
                "type": e.entity_type,
                "text": e.text,
                "start": e.start,
                "end": e.end,
                "score": e.score,
            }
            for e in result.entities
        ],
    )


@router.post("/redact", response_model=PIIRedactResponse)
async def redact_pii(request: PIIRedactRequest):
    """Detecte et masque les PII dans un texte."""
    redactor = PIIRedactor(strategy=request.strategy)
    result = redactor.redact(
        text=request.text,
        language=request.language,
        entities_to_redact=request.entities,
    )

    return PIIRedactResponse(**result)
