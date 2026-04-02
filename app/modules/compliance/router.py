from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional

from app.modules.compliance.eu_ai_act import EUAIActComplianceChecker
from app.modules.compliance.risk_classifier import RiskClassifier
from app.modules.compliance.audit_logger import AuditLogger

router = APIRouter(prefix="/api/v1/compliance", tags=["Compliance"])

audit_logger = AuditLogger()


class ClassifyRiskRequest(BaseModel):
    system_description: str = Field(..., description="Description du systeme IA")
    domain: str = Field(..., description="Domaine d'application (ex: recrutement, sante)")


class AssessComplianceRequest(BaseModel):
    description: str = Field(..., description="Description du systeme")
    domain: str = Field(..., description="Domaine d'application")
    has_risk_management: bool = False
    has_data_governance: bool = False
    has_technical_docs: bool = False
    has_logging: bool = False
    has_transparency: bool = False
    has_human_oversight: bool = False
    has_accuracy_testing: bool = False
    has_cybersecurity: bool = False


class AuditQueryRequest(BaseModel):
    date: Optional[str] = Field(default=None, description="Date (YYYY-MM-DD)")
    component: Optional[str] = Field(default=None, description="Composant systeme")
    risk_level: Optional[str] = Field(default=None, description="Niveau de risque")
    limit: int = Field(default=50, ge=1, le=1000)


@router.post("/classify-risk")
async def classify_risk(request: ClassifyRiskRequest):
    """Classifie le niveau de risque d'un systeme IA selon l'EU AI Act."""
    checker = EUAIActComplianceChecker()
    return checker.classify_risk(request.system_description, request.domain)


@router.post("/assess")
async def assess_compliance(request: AssessComplianceRequest):
    """Evalue la conformite globale d'un systeme IA."""
    checker = EUAIActComplianceChecker()
    return checker.assess_compliance(request.model_dump())


@router.post("/audit/query")
async def query_audit_log(request: AuditQueryRequest):
    """Interroge le journal d'audit."""
    entries = audit_logger.get_entries(
        date=request.date,
        component=request.component,
        risk_level=request.risk_level,
        limit=request.limit,
    )
    return {"entries": entries, "count": len(entries)}


@router.get("/audit/verify")
async def verify_audit_integrity(date: Optional[str] = None):
    """Verifie l'integrite de la chaine d'audit."""
    return audit_logger.verify_integrity(date=date)
