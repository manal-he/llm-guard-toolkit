import pytest
from app.modules.pii_detection.detector import PIIDetector
from app.modules.pii_detection.redactor import PIIRedactor


class TestPIIDetection:

    def setup_method(self):
        self.detector = PIIDetector()

    def test_detects_email(self):
        """Detecte les adresses email."""
        result = self.detector.detect("Contact me at john@example.com")
        assert result.has_pii is True
        assert "EMAIL_ADDRESS" in result.entity_types

    def test_detects_phone_number(self):
        """Detecte les numeros de telephone."""
        result = self.detector.detect("Call me at +33 6 12 34 56 78")
        assert result.has_pii is True

    def test_detects_credit_card(self):
        """Detecte les numeros de carte bancaire."""
        result = self.detector.detect("My card is 4532 1234 5678 9012")
        assert result.has_pii is True
        assert "CREDIT_CARD" in result.entity_types

    def test_detects_ip_address(self):
        """Detecte les adresses IP."""
        result = self.detector.detect("Server IP: 192.168.1.100")
        assert result.has_pii is True
        assert "IP_ADDRESS" in result.entity_types

    def test_no_pii_in_clean_text(self):
        """Aucun PII dans un texte propre."""
        result = self.detector.detect("The weather is nice today")
        assert result.has_pii is False
        assert result.entity_count == 0

    def test_multiple_pii(self):
        """Detecte plusieurs PII dans un meme texte."""
        result = self.detector.detect(
            "Email: test@test.com, Card: 4532 1234 5678 9012"
        )
        assert result.has_pii is True
        assert result.entity_count >= 2

    def test_risk_score_high_for_credit_card(self):
        """Score de risque eleve pour carte bancaire."""
        result = self.detector.detect("Card: 4532 1234 5678 9012")
        assert result.risk_score > 0.5


class TestPIIRedactor:

    def setup_method(self):
        self.redactor = PIIRedactor(strategy="replace")

    def test_redact_email(self):
        """Masque les emails."""
        result = self.redactor.redact("Email: john@example.com")
        assert "john@example.com" not in result["redacted_text"]
        assert result["entity_count"] >= 1

    def test_redact_credit_card(self):
        """Masque les cartes bancaires."""
        result = self.redactor.redact("Card: 4532 1234 5678 9012")
        assert "4532 1234 5678 9012" not in result["redacted_text"]

    def test_no_change_for_clean_text(self):
        """Pas de changement pour un texte sans PII."""
        text = "Hello world, nice weather today"
        result = self.redactor.redact(text)
        assert result["redacted_text"] == text
        assert result["entity_count"] == 0

    def test_mask_strategy(self):
        """Test de la strategie de masquage partiel."""
        redactor = PIIRedactor(strategy="mask")
        result = redactor.redact("Email: john@example.com")
        assert result["entity_count"] >= 1
