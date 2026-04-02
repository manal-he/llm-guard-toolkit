from typing import Optional
from app.modules.pii_detection.detector import PIIDetector, PIIDetectionResult

try:
    from presidio_anonymizer import AnonymizerEngine
    from presidio_anonymizer.entities import OperatorConfig, RecognizerResult

    HAS_ANONYMIZER = True
except ImportError:
    HAS_ANONYMIZER = False


class PIIRedactor:
    """
    Masquage des PII detectees dans le texte.

    Strategies de masquage :
    - replace: Remplace par un placeholder (<PERSON>, <EMAIL>, etc.)
    - hash: Remplace par un hash
    - mask: Masque partiellement (j***@e***.com)
    - encrypt: Chiffre la valeur (reversible)
    """

    def __init__(self, strategy: str = "replace"):
        self.strategy = strategy
        self.detector = PIIDetector()
        self._anonymizer = None

    def _load(self):
        if self._anonymizer is None and HAS_ANONYMIZER:
            self._anonymizer = AnonymizerEngine()

    def redact(
        self,
        text: str,
        language: str = "en",
        entities_to_redact: Optional[list[str]] = None,
    ) -> dict:
        """
        Detecte et masque les PII dans un texte.

        Returns:
            {
                "original_text": str,
                "redacted_text": str,
                "entities_found": list,
                "entity_count": int
            }
        """
        detection = self.detector.detect(text, language=language)

        if not detection.has_pii:
            return {
                "original_text": text,
                "redacted_text": text,
                "entities_found": [],
                "entity_count": 0,
            }

        # Filtrer les entites si necessaire
        entities = detection.entities
        if entities_to_redact:
            entities = [e for e in entities if e.entity_type in entities_to_redact]

        # Masquer les PII (du dernier au premier pour preserver les indices)
        redacted = text
        sorted_entities = sorted(entities, key=lambda e: e.start, reverse=True)
        for entity in sorted_entities:
            placeholder = f"<{entity.entity_type}>"
            if self.strategy == "mask":
                placeholder = self._mask_value(entity.text, entity.entity_type)
            elif self.strategy == "hash":
                import hashlib

                placeholder = hashlib.sha256(entity.text.encode()).hexdigest()[:12]

            redacted = redacted[: entity.start] + placeholder + redacted[entity.end :]

        entities_info = [
            {
                "type": e.entity_type,
                "original": e.text,
                "position": {"start": e.start, "end": e.end},
                "score": e.score,
            }
            for e in entities
        ]

        return {
            "original_text": text,
            "redacted_text": redacted,
            "entities_found": entities_info,
            "entity_count": len(entities),
        }

    def _mask_value(self, value: str, entity_type: str) -> str:
        """Masque partiellement une valeur PII."""
        if entity_type == "EMAIL_ADDRESS" and "@" in value:
            parts = value.split("@")
            local = parts[0][0] + "***"
            domain = parts[1][0] + "***" + parts[1][parts[1].rfind(".") :]
            return f"{local}@{domain}"
        elif entity_type == "PHONE_NUMBER":
            return value[:3] + "****" + value[-2:]
        elif entity_type == "CREDIT_CARD":
            return "****-****-****-" + value[-4:]
        elif entity_type == "PERSON":
            return value[0] + "***"
        else:
            if len(value) > 4:
                return value[:2] + "*" * (len(value) - 4) + value[-2:]
            return "****"
