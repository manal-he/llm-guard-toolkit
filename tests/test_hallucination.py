import pytest
from app.modules.hallucination.scorer import HallucinationScore


class TestHallucinationScore:

    def test_score_dataclass(self):
        """Verifie la creation du score d'hallucination."""
        score = HallucinationScore(
            overall_score=0.3,
            reliability=0.7,
            consistency=0.8,
            groundedness=0.6,
            factuality=0.7,
            verdict="RELIABLE",
            details={},
        )
        assert score.overall_score == 0.3
        assert score.verdict == "RELIABLE"

    def test_verdict_categories(self):
        """Verifie les categories de verdict."""
        reliable = HallucinationScore(
            overall_score=0.1, reliability=0.9,
            consistency=0.9, groundedness=0.9, factuality=0.9,
            verdict="RELIABLE", details={},
        )
        assert reliable.verdict == "RELIABLE"

        uncertain = HallucinationScore(
            overall_score=0.5, reliability=0.5,
            consistency=0.5, groundedness=0.5, factuality=0.5,
            verdict="UNCERTAIN", details={},
        )
        assert uncertain.verdict == "UNCERTAIN"

        hallucinated = HallucinationScore(
            overall_score=0.8, reliability=0.2,
            consistency=0.2, groundedness=0.2, factuality=0.2,
            verdict="LIKELY_HALLUCINATED", details={},
        )
        assert hallucinated.verdict == "LIKELY_HALLUCINATED"

    def test_reliability_inverse_of_score(self):
        """Fiabilite = inverse du score d'hallucination."""
        score = HallucinationScore(
            overall_score=0.3, reliability=0.7,
            consistency=0.8, groundedness=0.6, factuality=0.7,
            verdict="RELIABLE", details={},
        )
        assert abs(score.reliability - (1.0 - score.overall_score)) < 0.01
