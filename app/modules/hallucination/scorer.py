from dataclasses import dataclass
from typing import Optional


@dataclass
class HallucinationScore:
    """
    Score composite d'hallucination.

    overall_score : 0.0 (aucune hallucination) a 1.0 (hallucination certaine)
    reliability   : 0.0 (non fiable) a 1.0 (tres fiable)
    """

    overall_score: float
    reliability: float
    consistency: float
    groundedness: float
    factuality: float
    verdict: str  # "RELIABLE", "UNCERTAIN", "LIKELY_HALLUCINATED"
    details: dict


class HallucinationScorer:
    """
    Combine toutes les methodes de detection en un score unique.

    Chaque methode couvre un aspect different :
    - Consistency  -> Le modele est-il sur de sa reponse ?
    - Groundedness -> La reponse respecte-t-elle le contexte ?
    - Factuality   -> Les faits sont-ils corrects ?

    Le score final est une moyenne ponderee de ces trois aspects.
    """

    def __init__(self, llm_client):
        from app.modules.hallucination.strategies import (
            SelfConsistencyChecker,
            GroundednessChecker,
            CrossReferenceChecker,
        )

        self.consistency_checker = SelfConsistencyChecker(llm_client)
        self.groundedness_checker = GroundednessChecker(llm_client)
        self.cross_ref_checker = CrossReferenceChecker(llm_client)

    async def score(
        self,
        question: str,
        llm_response: str,
        context: Optional[str] = None,
        check_facts: bool = True,
    ) -> HallucinationScore:
        """Calcule un score d'hallucination complet."""

        # 1. Verification de coherence (toujours)
        consistency = await self.consistency_checker.check(question, llm_response)
        consistency_score = consistency["consistency_score"]

        # 2. Verification d'ancrage (si contexte fourni)
        groundedness_score = 1.0
        groundedness_details = {}
        if context:
            groundedness = await self.groundedness_checker.check(context, llm_response)
            groundedness_score = groundedness["groundedness_score"]
            groundedness_details = groundedness

        # 3. Verification factuelle (optionnel, couteux)
        factuality_score = 1.0
        factuality_details = {}
        if check_facts:
            factuality = await self.cross_ref_checker.check(question, llm_response)
            factuality_score = factuality["factuality_score"]
            factuality_details = factuality

        # Score pondere
        weights = {"consistency": 0.3, "groundedness": 0.4, "factuality": 0.3}
        if not context:
            weights = {"consistency": 0.4, "groundedness": 0.0, "factuality": 0.6}
        if not check_facts:
            weights = {"consistency": 0.5, "groundedness": 0.5, "factuality": 0.0}
            if not context:
                weights = {"consistency": 1.0, "groundedness": 0.0, "factuality": 0.0}

        # Le score d'hallucination = inverse de la fiabilite
        reliability_score = (
            consistency_score * weights["consistency"]
            + groundedness_score * weights["groundedness"]
            + factuality_score * weights["factuality"]
        )

        hallucination_score = 1.0 - reliability_score

        # Verdict
        if hallucination_score < 0.3:
            verdict = "RELIABLE"
        elif hallucination_score < 0.6:
            verdict = "UNCERTAIN"
        else:
            verdict = "LIKELY_HALLUCINATED"

        return HallucinationScore(
            overall_score=round(hallucination_score, 3),
            reliability=round(reliability_score, 3),
            consistency=round(consistency_score, 3),
            groundedness=round(groundedness_score, 3),
            factuality=round(factuality_score, 3),
            verdict=verdict,
            details={
                "consistency": consistency,
                "groundedness": groundedness_details,
                "factuality": factuality_details,
                "weights": weights,
            },
        )
