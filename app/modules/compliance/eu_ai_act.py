from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


class RiskCategory(str, Enum):
    UNACCEPTABLE = "unacceptable"
    HIGH = "high"
    LIMITED = "limited"
    MINIMAL = "minimal"


class ComplianceStatus(str, Enum):
    COMPLIANT = "compliant"
    PARTIALLY_COMPLIANT = "partially_compliant"
    NON_COMPLIANT = "non_compliant"
    NOT_ASSESSED = "not_assessed"


@dataclass
class ComplianceRequirement:
    """Represente une exigence de conformite de l'EU AI Act."""

    id: str
    article: str
    title: str
    description: str
    risk_level: RiskCategory
    status: ComplianceStatus = ComplianceStatus.NOT_ASSESSED
    score: float = 0.0
    evidence: list = field(default_factory=list)
    last_assessed: Optional[datetime] = None
    assessor: Optional[str] = None
    notes: str = ""


class EUAIActComplianceChecker:
    """
    Verifie la conformite d'un systeme IA avec l'EU AI Act.

    Ce module maintient un registre de toutes les exigences
    reglementaires et permet de :
    1. Classifier le risque du systeme
    2. Identifier les exigences applicables
    3. Evaluer le niveau de conformite
    4. Generer des rapports d'audit
    """

    REQUIREMENTS = {
        "high": [
            ComplianceRequirement(
                id="ART_9",
                article="Article 9",
                title="Systeme de gestion des risques",
                description=(
                    "Mise en place d'un systeme de gestion des risques continu, "
                    "iteratif, documente et mis a jour tout au long du cycle de vie."
                ),
                risk_level=RiskCategory.HIGH,
            ),
            ComplianceRequirement(
                id="ART_10",
                article="Article 10",
                title="Gouvernance des donnees",
                description=(
                    "Les jeux de donnees d'entrainement doivent etre pertinents, "
                    "representatifs, exempts d'erreurs et complets."
                ),
                risk_level=RiskCategory.HIGH,
            ),
            ComplianceRequirement(
                id="ART_11",
                article="Article 11",
                title="Documentation technique",
                description=(
                    "Documentation technique detaillee demontrant la conformite "
                    "avant la mise sur le marche."
                ),
                risk_level=RiskCategory.HIGH,
            ),
            ComplianceRequirement(
                id="ART_12",
                article="Article 12",
                title="Journalisation",
                description=(
                    "Capacite d'enregistrement automatique des evenements (logs) "
                    "pendant toute la duree de vie du systeme."
                ),
                risk_level=RiskCategory.HIGH,
            ),
            ComplianceRequirement(
                id="ART_13",
                article="Article 13",
                title="Transparence",
                description=(
                    "Les systemes IA a haut risque doivent etre concus de maniere "
                    "suffisamment transparente pour permettre aux utilisateurs "
                    "d'interpreter les resultats."
                ),
                risk_level=RiskCategory.HIGH,
            ),
            ComplianceRequirement(
                id="ART_14",
                article="Article 14",
                title="Supervision humaine",
                description=(
                    "Les systemes IA a haut risque doivent etre concus pour "
                    "permettre une supervision humaine effective."
                ),
                risk_level=RiskCategory.HIGH,
            ),
            ComplianceRequirement(
                id="ART_15",
                article="Article 15",
                title="Precision et robustesse",
                description=(
                    "Les systemes IA doivent atteindre un niveau de precision, "
                    "de robustesse et de cybersecurite approprie."
                ),
                risk_level=RiskCategory.HIGH,
            ),
        ],
        "limited": [
            ComplianceRequirement(
                id="ART_52_1",
                article="Article 52(1)",
                title="Obligation de transparence - Chatbot",
                description=(
                    "Les utilisateurs doivent etre informes qu'ils interagissent "
                    "avec un systeme d'IA."
                ),
                risk_level=RiskCategory.LIMITED,
            ),
            ComplianceRequirement(
                id="ART_52_3",
                article="Article 52(3)",
                title="Obligation de transparence - Deepfake",
                description=(
                    "Le contenu genere par IA (deepfake) doit etre clairement "
                    "etiquete comme tel."
                ),
                risk_level=RiskCategory.LIMITED,
            ),
        ],
    }

    # Domaines a risque eleve
    HIGH_RISK_DOMAINS = [
        "recrutement",
        "education",
        "credit_scoring",
        "services_financiers",
        "application_loi",
        "migration",
        "infrastructure_critique",
        "sante",
        "justice",
    ]

    UNACCEPTABLE_USE_CASES = [
        "manipulation_subliminale",
        "exploitation_vulnerabilites",
        "scoring_social_gouvernement",
        "identification_biometrique_temps_reel",
    ]

    def classify_risk(self, system_description: str, domain: str) -> dict:
        """Classifie le niveau de risque d'un systeme IA."""
        domain_lower = domain.lower().replace(" ", "_")

        if domain_lower in [u.lower() for u in self.UNACCEPTABLE_USE_CASES]:
            return {
                "risk_category": RiskCategory.UNACCEPTABLE.value,
                "is_allowed": False,
                "explanation": "Ce cas d'usage est interdit par l'EU AI Act.",
                "applicable_requirements": [],
            }

        if domain_lower in [d.lower() for d in self.HIGH_RISK_DOMAINS]:
            requirements = self.REQUIREMENTS.get("high", [])
            return {
                "risk_category": RiskCategory.HIGH.value,
                "is_allowed": True,
                "explanation": (
                    f"Le domaine '{domain}' est classifie a haut risque. "
                    "Des obligations strictes s'appliquent."
                ),
                "applicable_requirements": [
                    {
                        "id": r.id,
                        "article": r.article,
                        "title": r.title,
                        "description": r.description,
                    }
                    for r in requirements
                ],
            }

        # Verifier si c'est un chatbot ou systeme de recommandation
        limited_keywords = ["chatbot", "conversationnel", "recommandation", "deepfake", "generation"]
        if any(kw in system_description.lower() for kw in limited_keywords):
            requirements = self.REQUIREMENTS.get("limited", [])
            return {
                "risk_category": RiskCategory.LIMITED.value,
                "is_allowed": True,
                "explanation": (
                    "Ce systeme est classifie a risque limite. "
                    "Des obligations de transparence s'appliquent."
                ),
                "applicable_requirements": [
                    {
                        "id": r.id,
                        "article": r.article,
                        "title": r.title,
                        "description": r.description,
                    }
                    for r in requirements
                ],
            }

        return {
            "risk_category": RiskCategory.MINIMAL.value,
            "is_allowed": True,
            "explanation": "Ce systeme est classifie a risque minimal. Pas d'obligations specifiques.",
            "applicable_requirements": [],
        }

    def assess_compliance(self, system_info: dict) -> dict:
        """Evalue le niveau de conformite global d'un systeme."""
        classification = self.classify_risk(
            system_info.get("description", ""),
            system_info.get("domain", ""),
        )

        checks = {
            "risk_management": system_info.get("has_risk_management", False),
            "data_governance": system_info.get("has_data_governance", False),
            "technical_docs": system_info.get("has_technical_docs", False),
            "logging": system_info.get("has_logging", False),
            "transparency": system_info.get("has_transparency", False),
            "human_oversight": system_info.get("has_human_oversight", False),
            "accuracy_testing": system_info.get("has_accuracy_testing", False),
            "cybersecurity": system_info.get("has_cybersecurity", False),
        }

        total = len(checks)
        compliant_count = sum(1 for v in checks.values() if v)
        compliance_score = compliant_count / total if total else 0

        if compliance_score >= 0.8:
            status = ComplianceStatus.COMPLIANT.value
        elif compliance_score >= 0.5:
            status = ComplianceStatus.PARTIALLY_COMPLIANT.value
        else:
            status = ComplianceStatus.NON_COMPLIANT.value

        return {
            "classification": classification,
            "compliance_score": round(compliance_score, 2),
            "compliance_status": status,
            "checks": checks,
            "compliant_count": compliant_count,
            "total_checks": total,
            "recommendations": [
                f"Mettre en place: {k.replace('_', ' ')}"
                for k, v in checks.items()
                if not v
            ],
        }
