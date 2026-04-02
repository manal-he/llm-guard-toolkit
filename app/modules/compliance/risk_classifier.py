from dataclasses import dataclass
from typing import Optional


@dataclass
class RiskAssessment:
    risk_level: str
    risk_score: float
    factors: list[dict]
    recommendations: list[str]


class RiskClassifier:
    """
    Classifie le niveau de risque d'une interaction LLM.

    Analyse plusieurs facteurs :
    - Type de donnees traitees
    - Domaine d'application
    - Impact potentiel sur les utilisateurs
    - Presence de PII
    - Risque d'hallucination
    """

    RISK_FACTORS = {
        "pii_detected": {"weight": 0.3, "description": "Donnees personnelles detectees"},
        "injection_attempt": {"weight": 0.25, "description": "Tentative d'injection detectee"},
        "high_hallucination": {"weight": 0.2, "description": "Risque d'hallucination eleve"},
        "sensitive_domain": {"weight": 0.15, "description": "Domaine sensible"},
        "no_human_oversight": {"weight": 0.1, "description": "Pas de supervision humaine"},
    }

    SENSITIVE_DOMAINS = [
        "sante",
        "finance",
        "juridique",
        "education",
        "recrutement",
        "securite",
    ]

    def assess(
        self,
        has_pii: bool = False,
        injection_detected: bool = False,
        hallucination_score: float = 0.0,
        domain: str = "",
        has_human_oversight: bool = True,
    ) -> RiskAssessment:
        """Evalue le risque d'une interaction."""
        factors = []
        total_score = 0.0

        if has_pii:
            factor = self.RISK_FACTORS["pii_detected"]
            total_score += factor["weight"]
            factors.append({"name": "pii_detected", **factor, "active": True})

        if injection_detected:
            factor = self.RISK_FACTORS["injection_attempt"]
            total_score += factor["weight"]
            factors.append({"name": "injection_attempt", **factor, "active": True})

        if hallucination_score > 0.5:
            factor = self.RISK_FACTORS["high_hallucination"]
            total_score += factor["weight"] * hallucination_score
            factors.append({"name": "high_hallucination", **factor, "active": True})

        if domain.lower() in self.SENSITIVE_DOMAINS:
            factor = self.RISK_FACTORS["sensitive_domain"]
            total_score += factor["weight"]
            factors.append({"name": "sensitive_domain", **factor, "active": True})

        if not has_human_oversight:
            factor = self.RISK_FACTORS["no_human_oversight"]
            total_score += factor["weight"]
            factors.append({"name": "no_human_oversight", **factor, "active": True})

        # Determiner le niveau
        if total_score >= 0.7:
            risk_level = "critical"
        elif total_score >= 0.5:
            risk_level = "high"
        elif total_score >= 0.3:
            risk_level = "medium"
        else:
            risk_level = "low"

        recommendations = []
        if has_pii:
            recommendations.append("Activer le masquage automatique des PII")
        if injection_detected:
            recommendations.append("Bloquer la requete et alerter l'equipe securite")
        if hallucination_score > 0.5:
            recommendations.append("Ajouter une verification factuelle avant reponse")
        if not has_human_oversight:
            recommendations.append("Mettre en place une supervision humaine")

        return RiskAssessment(
            risk_level=risk_level,
            risk_score=round(total_score, 3),
            factors=factors,
            recommendations=recommendations,
        )
