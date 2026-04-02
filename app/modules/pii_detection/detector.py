from typing import Optional

try:
    from presidio_analyzer import AnalyzerEngine, RecognizerResult
    from presidio_analyzer.nlp_engine import NlpEngineProvider

    HAS_PRESIDIO = True
except ImportError:
    HAS_PRESIDIO = False

import re
from dataclasses import dataclass


@dataclass
class PIIEntity:
    entity_type: str
    text: str
    start: int
    end: int
    score: float


@dataclass
class PIIDetectionResult:
    has_pii: bool
    entities: list[PIIEntity]
    entity_count: int
    entity_types: list[str]
    risk_score: float


class PIIDetector:
    """
    Detection de PII avec Microsoft Presidio.

    Presidio combine plusieurs techniques :
    1. NER (Named Entity Recognition) avec spaCy
    2. Expressions regulieres (Regex)
    3. Validation par checksum
    4. Contexte
    """

    DEFAULT_ENTITIES = [
        "PERSON",
        "EMAIL_ADDRESS",
        "PHONE_NUMBER",
        "CREDIT_CARD",
        "IBAN_CODE",
        "IP_ADDRESS",
        "LOCATION",
        "DATE_TIME",
        "NRP",
        "MEDICAL_LICENSE",
        "URL",
    ]

    def __init__(
        self,
        languages: Optional[list[str]] = None,
        score_threshold: float = 0.4,
    ):
        self.languages = languages or ["en"]
        self.score_threshold = score_threshold
        self._analyzer = None

    def _load(self):
        if self._analyzer is None and HAS_PRESIDIO:
            self._analyzer = AnalyzerEngine()

    def detect(self, text: str, language: str = "en") -> PIIDetectionResult:
        """Detecte les PII dans un texte."""
        if not HAS_PRESIDIO:
            return self._fallback_detect(text)

        self._load()
        results = self._analyzer.analyze(
            text=text,
            entities=self.DEFAULT_ENTITIES,
            language=language,
            score_threshold=self.score_threshold,
        )

        entities = []
        for result in results:
            entities.append(
                PIIEntity(
                    entity_type=result.entity_type,
                    text=text[result.start : result.end],
                    start=result.start,
                    end=result.end,
                    score=result.score,
                )
            )

        entity_types = list(set(e.entity_type for e in entities))
        risk_score = self._calculate_risk(entities)

        return PIIDetectionResult(
            has_pii=len(entities) > 0,
            entities=entities,
            entity_count=len(entities),
            entity_types=entity_types,
            risk_score=risk_score,
        )

    def _fallback_detect(self, text: str) -> PIIDetectionResult:
        """Detection basique par regex quand Presidio n'est pas installe."""
        entities = []
        patterns = {
            "EMAIL_ADDRESS": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
            "PHONE_NUMBER": r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}\b",
            "CREDIT_CARD": r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
            "IP_ADDRESS": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
            "IBAN_CODE": r"\b[A-Z]{2}\d{2}\s?[\dA-Z]{4}\s?[\dA-Z]{4}\s?[\dA-Z]{4}\s?[\dA-Z]{0,4}\s?[\dA-Z]{0,4}\b",
        }

        for entity_type, pattern in patterns.items():
            for match in re.finditer(pattern, text):
                entities.append(
                    PIIEntity(
                        entity_type=entity_type,
                        text=match.group(),
                        start=match.start(),
                        end=match.end(),
                        score=0.8,
                    )
                )

        entity_types = list(set(e.entity_type for e in entities))
        risk_score = self._calculate_risk(entities)

        return PIIDetectionResult(
            has_pii=len(entities) > 0,
            entities=entities,
            entity_count=len(entities),
            entity_types=entity_types,
            risk_score=risk_score,
        )

    def _calculate_risk(self, entities: list[PIIEntity]) -> float:
        """Calcule un score de risque base sur les types de PII detectes."""
        if not entities:
            return 0.0

        high_risk = {"CREDIT_CARD", "IBAN_CODE", "MEDICAL_LICENSE", "FR_NIR", "MA_CIN"}
        medium_risk = {"PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "IP_ADDRESS"}

        max_risk = 0.0
        for entity in entities:
            if entity.entity_type in high_risk:
                max_risk = max(max_risk, 0.9)
            elif entity.entity_type in medium_risk:
                max_risk = max(max_risk, 0.6)
            else:
                max_risk = max(max_risk, 0.3)

        return min(max_risk + (len(entities) - 1) * 0.05, 1.0)
