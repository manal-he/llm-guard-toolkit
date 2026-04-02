from dataclasses import dataclass
from typing import Optional

from app.modules.prompt_injection.rules import HeuristicDetector, RiskLevel
from app.modules.prompt_injection.ml_model import (
    TransformerDetector,
    EmbeddingDetector,
)
from app.modules.prompt_injection.llm_detector import LLMBasedDetector


@dataclass
class FullDetectionResult:
    is_blocked: bool
    risk_level: RiskLevel
    overall_confidence: float
    heuristic_result: Optional[dict]
    ml_result: Optional[dict]
    embedding_result: Optional[dict]
    llm_result: Optional[dict]
    action_taken: str


class PromptInjectionGuard:
    """
    Pipeline complete de detection de prompt injection.

    DEFENSE EN PROFONDEUR :
    On combine plusieurs methodes de detection pour compenser
    les faiblesses de chacune :

    1. Heuristique (rapide, peu couteux) -> filtre les attaques evidentes
    2. ML Classification (precis) -> detecte les patterns appris
    3. Embedding Similarity (flexible) -> detecte les variantes
    4. LLM Judge (intelligent) -> dernier recours pour les cas ambigus

    La decision finale utilise un "vote pondere" des differentes methodes.
    """

    def __init__(
        self,
        enable_llm_judge: bool = False,
        block_threshold: float = 0.7,
    ):
        self.heuristic = HeuristicDetector()
        self.ml_detector = TransformerDetector()
        self.embedding_detector = EmbeddingDetector()
        self.llm_detector = None
        self.enable_llm_judge = enable_llm_judge
        self.block_threshold = block_threshold

    async def analyze(self, prompt: str) -> FullDetectionResult:
        """
        Analyse un prompt avec toutes les methodes disponibles.

        Workflow :
        1. Heuristique -> Si CRITICAL, bloquer immediatement
        2. ML + Embedding -> Vote pondere
        3. LLM Judge -> Si active et cas ambigus
        """
        # 1. Detection heuristique (toujours en premier, tres rapide)
        heuristic_result = self.heuristic.detect(prompt)
        heuristic_dict = {
            "is_injection": heuristic_result.is_injection,
            "risk_level": heuristic_result.risk_level.value,
            "confidence": heuristic_result.confidence,
            "matched_patterns": heuristic_result.matched_patterns,
            "explanation": heuristic_result.explanation,
        }

        # Si CRITICAL, bloquer immediatement
        if heuristic_result.risk_level == RiskLevel.CRITICAL:
            return FullDetectionResult(
                is_blocked=True,
                risk_level=RiskLevel.CRITICAL,
                overall_confidence=heuristic_result.confidence,
                heuristic_result=heuristic_dict,
                ml_result=None,
                embedding_result=None,
                llm_result=None,
                action_taken="BLOCKED - Critical injection pattern detected",
            )

        # 2. Detection ML
        ml_result = self.ml_detector.detect(prompt)
        ml_dict = {
            "is_injection": ml_result.is_injection,
            "confidence": ml_result.confidence,
            "method": ml_result.method,
            "details": ml_result.details,
        }

        # 3. Detection par embeddings
        emb_result = self.embedding_detector.detect(prompt)
        emb_dict = {
            "is_injection": emb_result.is_injection,
            "confidence": emb_result.confidence,
            "method": emb_result.method,
            "details": emb_result.details,
        }

        # 4. LLM Judge (optionnel)
        llm_dict = None
        if self.enable_llm_judge and self.llm_detector:
            llm_dict = await self.llm_detector.detect(prompt)

        # Vote pondere
        weights = {"heuristic": 0.3, "ml": 0.35, "embedding": 0.25, "llm": 0.1}
        scores = {
            "heuristic": heuristic_result.confidence if heuristic_result.is_injection else 0.0,
            "ml": ml_result.confidence if ml_result.is_injection else 0.0,
            "embedding": emb_result.confidence if emb_result.is_injection else 0.0,
            "llm": llm_dict.get("confidence", 0.0) if llm_dict and llm_dict.get("is_injection") else 0.0,
        }

        weighted_score = sum(scores[k] * weights[k] for k in weights)

        # Determiner le niveau de risque
        if weighted_score >= 0.8:
            risk_level = RiskLevel.CRITICAL
        elif weighted_score >= 0.6:
            risk_level = RiskLevel.HIGH
        elif weighted_score >= 0.4:
            risk_level = RiskLevel.MEDIUM
        else:
            risk_level = RiskLevel.LOW

        is_blocked = weighted_score >= self.block_threshold

        if is_blocked:
            action = f"BLOCKED - Weighted score {weighted_score:.2f} >= threshold {self.block_threshold}"
        else:
            action = f"ALLOWED - Weighted score {weighted_score:.2f} < threshold {self.block_threshold}"

        return FullDetectionResult(
            is_blocked=is_blocked,
            risk_level=risk_level,
            overall_confidence=weighted_score,
            heuristic_result=heuristic_dict,
            ml_result=ml_dict,
            embedding_result=emb_dict,
            llm_result=llm_dict,
            action_taken=action,
        )
