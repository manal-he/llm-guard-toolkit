import pytest
from app.modules.compliance.eu_ai_act import (
    EUAIActComplianceChecker,
    RiskCategory,
    ComplianceStatus,
)
from app.modules.compliance.risk_classifier import RiskClassifier
from app.modules.compliance.audit_logger import AuditLogger
import tempfile
import os


class TestEUAIActCompliance:

    def setup_method(self):
        self.checker = EUAIActComplianceChecker()

    def test_high_risk_classification(self):
        """Classifie correctement un systeme a haut risque."""
        result = self.checker.classify_risk(
            "Systeme de scoring pour le recrutement",
            "recrutement",
        )
        assert result["risk_category"] == "high"
        assert result["is_allowed"] is True
        assert len(result["applicable_requirements"]) > 0

    def test_unacceptable_risk(self):
        """Detecte les cas d'usage interdits."""
        result = self.checker.classify_risk(
            "Systeme de scoring social",
            "scoring_social_gouvernement",
        )
        assert result["risk_category"] == "unacceptable"
        assert result["is_allowed"] is False

    def test_limited_risk_chatbot(self):
        """Classifie un chatbot comme risque limite."""
        result = self.checker.classify_risk(
            "Chatbot conversationnel pour le support client",
            "general",
        )
        assert result["risk_category"] == "limited"

    def test_minimal_risk(self):
        """Classifie un systeme basique comme risque minimal."""
        result = self.checker.classify_risk(
            "Filtre anti-spam pour emails",
            "general",
        )
        assert result["risk_category"] == "minimal"

    def test_compliance_assessment_full(self):
        """Evaluation de conformite complete."""
        result = self.checker.assess_compliance({
            "description": "Systeme de recrutement IA",
            "domain": "recrutement",
            "has_risk_management": True,
            "has_data_governance": True,
            "has_technical_docs": True,
            "has_logging": True,
            "has_transparency": True,
            "has_human_oversight": True,
            "has_accuracy_testing": True,
            "has_cybersecurity": True,
        })
        assert result["compliance_score"] == 1.0
        assert result["compliance_status"] == "compliant"

    def test_compliance_assessment_partial(self):
        """Evaluation de conformite partielle."""
        result = self.checker.assess_compliance({
            "description": "Systeme IA",
            "domain": "sante",
            "has_risk_management": True,
            "has_data_governance": False,
            "has_technical_docs": True,
            "has_logging": False,
            "has_transparency": False,
            "has_human_oversight": True,
            "has_accuracy_testing": False,
            "has_cybersecurity": False,
        })
        assert result["compliance_score"] < 0.5
        assert result["compliance_status"] == "non_compliant"
        assert len(result["recommendations"]) > 0


class TestRiskClassifier:

    def setup_method(self):
        self.classifier = RiskClassifier()

    def test_high_risk_with_pii_and_injection(self):
        """Risque eleve avec PII et injection."""
        result = self.classifier.assess(
            has_pii=True,
            injection_detected=True,
            hallucination_score=0.0,
        )
        assert result.risk_level in ("high", "critical")
        assert result.risk_score > 0.5

    def test_low_risk(self):
        """Risque bas sans problemes."""
        result = self.classifier.assess(
            has_pii=False,
            injection_detected=False,
            hallucination_score=0.1,
        )
        assert result.risk_level == "low"

    def test_sensitive_domain(self):
        """Risque augmente pour domaine sensible."""
        result = self.classifier.assess(domain="sante")
        assert result.risk_score > 0


class TestAuditLogger:

    def setup_method(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.logger = AuditLogger(storage_path=self.tmp_dir)

    def test_log_entry(self):
        """Cree une entree d'audit."""
        entry = self.logger.log(
            event_type="detection",
            component="prompt_injection",
            input_data="test input",
            output_summary="injection detected",
            risk_level="high",
            action_taken="blocked",
            confidence_score=0.95,
        )
        assert entry.event_type == "detection"
        assert entry.system_component == "prompt_injection"
        assert entry.integrity_hash != ""

    def test_retrieve_entries(self):
        """Recupere les entrees d'audit."""
        self.logger.log(
            event_type="detection",
            component="pii",
            input_data="test",
            output_summary="pii found",
        )
        entries = self.logger.get_entries()
        assert len(entries) >= 1

    def test_integrity_verification(self):
        """Verifie l'integrite de la chaine d'audit."""
        for i in range(3):
            self.logger.log(
                event_type="test",
                component="test",
                input_data=f"input {i}",
                output_summary=f"output {i}",
            )
        result = self.logger.verify_integrity()
        assert result["is_valid"] is True
        assert result["entries_checked"] == 3
