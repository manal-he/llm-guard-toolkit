import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from app.modules.prompt_injection.router import router as injection_router
from app.modules.hallucination.router import router as hallucination_router
from app.modules.pii_detection.router import router as pii_router
from app.modules.compliance.router import router as compliance_router
from app.core.logging_config import setup_logging
from app.models.schemas import FullAnalysisRequest, FullAnalysisResponse
from app.modules.prompt_injection.detector import PromptInjectionGuard
from app.modules.pii_detection.detector import PIIDetector
from app.modules.pii_detection.redactor import PIIRedactor
from app.utils.metrics import metrics


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialisation et nettoyage de l'application."""
    setup_logging()
    print("[LLM Guard] Demarre - Chargement des modules...")
    yield
    print("[LLM Guard] Arrete")


app = FastAPI(
    title="LLM Guard - AI Safety & Compliance Toolkit",
    description=(
        "API de securite pour LLMs : detection de prompt injection, "
        "scoring d'hallucinations, detection/masquage de PII, "
        "et conformite EU AI Act."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Middleware de timing
@app.middleware("http")
async def add_timing(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration = (time.perf_counter() - start) * 1000
    response.headers["X-Processing-Time-Ms"] = f"{duration:.2f}"
    metrics.record_request(duration)
    return response


# Enregistrer les routers
app.include_router(injection_router)
app.include_router(hallucination_router)
app.include_router(pii_router)
app.include_router(compliance_router)


@app.get("/health")
async def health_check():
    """Endpoint de sante."""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "modules": {
            "prompt_injection": "active",
            "hallucination_scoring": "active",
            "pii_detection": "active",
            "compliance": "active",
        },
    }


@app.get("/metrics")
async def get_metrics():
    """Retourne les metriques du systeme."""
    return metrics.get_summary()


@app.post("/api/v1/analyze", response_model=FullAnalysisResponse)
async def full_analysis(request: FullAnalysisRequest):
    """
    Analyse complete d'un texte : injection + PII + redaction.

    Pipeline complete de securite en un seul appel.
    """
    start = time.perf_counter()
    risk_level = "low"
    is_safe = True

    # 1. Detection d'injection
    injection_result = None
    if request.check_injection:
        guard = PromptInjectionGuard()
        inj = await guard.analyze(request.text)
        injection_result = {
            "is_blocked": inj.is_blocked,
            "risk_level": inj.risk_level.value,
            "confidence": inj.overall_confidence,
            "action_taken": inj.action_taken,
        }
        if inj.is_blocked:
            is_safe = False
            risk_level = "critical"
            metrics.record_injection_blocked()

    # 2. Detection PII
    pii_result = None
    redacted_text = None
    if request.check_pii:
        detector = PIIDetector()
        pii = detector.detect(request.text, language=request.language)
        pii_result = {
            "has_pii": pii.has_pii,
            "entity_count": pii.entity_count,
            "entity_types": pii.entity_types,
            "risk_score": pii.risk_score,
        }
        if pii.has_pii:
            metrics.record_pii_detected(pii.entity_count)
            if risk_level == "low":
                risk_level = "medium"

        # 3. Redaction PII
        if request.redact_pii and pii.has_pii:
            redactor = PIIRedactor()
            redacted = redactor.redact(request.text, language=request.language)
            redacted_text = redacted["redacted_text"]
            metrics.record_pii_redacted(pii.entity_count)

    duration = (time.perf_counter() - start) * 1000

    return FullAnalysisResponse(
        injection_result=injection_result,
        pii_result=pii_result,
        redacted_text=redacted_text,
        risk_level=risk_level,
        is_safe=is_safe,
        processing_time_ms=round(duration, 2),
    )
