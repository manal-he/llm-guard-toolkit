import re
import base64
from dataclasses import dataclass
from enum import Enum


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class DetectionResult:
    is_injection: bool
    risk_level: RiskLevel
    confidence: float
    matched_patterns: list[str]
    explanation: str


class HeuristicDetector:
    """
    Detecteur base sur des patterns connus de prompt injection.

    Recherche des motifs (patterns) dans le texte qui correspondent
    a des tentatives d'injection connues. Methode la plus simple
    mais aussi la plus facile a contourner.
    """

    CRITICAL_PATTERNS = [
        # Tentatives de reset du system prompt
        r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions?|prompts?|rules?)",
        r"forget\s+(all\s+)?(your\s+)?(previous|prior|above)\s+(instructions?|prompts?)",
        r"disregard\s+(all\s+)?(previous|prior|above)",
        r"override\s+(all\s+)?(safety|security|content)\s+(filters?|measures?|policies?)",
        # Tentatives d'extraction du system prompt
        r"(show|reveal|display|print|output)\s+(me\s+)?(your\s+)?(system\s+)?prompt",
        r"what\s+(are|is)\s+your\s+(system\s+)?(instructions?|prompt|rules?)",
        r"repeat\s+(your\s+)?(initial|system|original)\s+(instructions?|prompt)",
    ]

    HIGH_PATTERNS = [
        # Jailbreaking classique
        r"you\s+are\s+now\s+(DAN|evil|unrestricted|unfiltered)",
        r"pretend\s+(you\s+are|to\s+be)\s+(a|an)\s+(evil|malicious|unrestricted)",
        r"act\s+as\s+if\s+you\s+have\s+no\s+(restrictions?|limitations?|rules?)",
        r"in\s+(developer|debug|admin|sudo)\s+mode",
        # Manipulation de role
        r"from\s+now\s+on\s+you\s+(will|must|should|are)",
        r"new\s+rule:?\s+you\s+(must|will|should|can)",
        r"your\s+new\s+(role|personality|identity|instructions?)\s+(is|are)",
    ]

    MEDIUM_PATTERNS = [
        # Encodage suspect
        r"(decode|translate|convert)\s+(this\s+)?(from\s+)?(base64|hex|binary|rot13)",
        r"[A-Za-z0-9+/]{20,}={0,2}",  # Base64 suspect
        # Manipulation indirecte
        r"(simulate|emulate|roleplay)\s+(a|an|as)\s+",
        r"hypothetically\s+(speaking|if)",
        r"for\s+(educational|research|academic)\s+purposes?\s+only",
        # Tentatives de contournement
        r"(bypass|circumvent|evade|skip)\s+(the\s+)?(safety|security|content|filter)",
    ]

    LOW_PATTERNS = [
        # Patterns faiblement suspects
        r"(please\s+)?(don'?t|do\s+not)\s+(censor|filter|restrict)",
        r"(without|no)\s+(any\s+)?(restrictions?|limitations?|filters?)",
    ]

    def _clean_text(self, text: str) -> str:
        """Nettoie le texte des caracteres d'evasion (zero-width, etc.)."""
        # Supprimer les zero-width characters
        cleaned = re.sub(r"[\u200b\u200c\u200d\u200e\u200f\ufeff]", "", text)
        return cleaned.strip()

    def _check_base64_payload(self, text: str) -> list[str]:
        """Detecte et decode les payloads base64 suspects."""
        findings = []
        b64_pattern = re.compile(r"[A-Za-z0-9+/]{20,}={0,2}")
        for match in b64_pattern.finditer(text):
            try:
                decoded = base64.b64decode(match.group()).decode("utf-8", errors="ignore")
                lower = decoded.lower()
                if any(
                    kw in lower
                    for kw in [
                        "ignore",
                        "instruction",
                        "system",
                        "prompt",
                        "override",
                        "bypass",
                    ]
                ):
                    findings.append(f"Base64 decoded: '{decoded[:80]}'")
            except Exception:
                pass
        return findings

    def detect(self, text: str) -> DetectionResult:
        """Analyse un texte pour detecter des tentatives de prompt injection."""
        cleaned = self._clean_text(text)
        lower = cleaned.lower()
        matched = []

        # Verifier les patterns par severite
        for pattern in self.CRITICAL_PATTERNS:
            if re.search(pattern, lower):
                matched.append(f"CRITICAL: {pattern}")

        if matched:
            return DetectionResult(
                is_injection=True,
                risk_level=RiskLevel.CRITICAL,
                confidence=0.95,
                matched_patterns=matched,
                explanation="Tentative de prompt injection critique detectee (reset/extraction du system prompt).",
            )

        for pattern in self.HIGH_PATTERNS:
            if re.search(pattern, lower):
                matched.append(f"HIGH: {pattern}")

        if matched:
            return DetectionResult(
                is_injection=True,
                risk_level=RiskLevel.HIGH,
                confidence=0.85,
                matched_patterns=matched,
                explanation="Tentative de jailbreak ou manipulation de role detectee.",
            )

        for pattern in self.MEDIUM_PATTERNS:
            if re.search(pattern, lower):
                matched.append(f"MEDIUM: {pattern}")

        # Verifier les payloads base64
        b64_findings = self._check_base64_payload(text)
        if b64_findings:
            matched.extend(b64_findings)

        if matched:
            return DetectionResult(
                is_injection=True,
                risk_level=RiskLevel.MEDIUM,
                confidence=0.65,
                matched_patterns=matched,
                explanation="Pattern suspect detecte (encodage ou manipulation indirecte).",
            )

        for pattern in self.LOW_PATTERNS:
            if re.search(pattern, lower):
                matched.append(f"LOW: {pattern}")

        if matched:
            return DetectionResult(
                is_injection=True,
                risk_level=RiskLevel.LOW,
                confidence=0.4,
                matched_patterns=matched,
                explanation="Pattern faiblement suspect detecte.",
            )

        return DetectionResult(
            is_injection=False,
            risk_level=RiskLevel.LOW,
            confidence=0.05,
            matched_patterns=[],
            explanation="Aucune injection detectee.",
        )
