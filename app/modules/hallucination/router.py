from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional

from app.modules.hallucination.scorer import HallucinationScorer
from app.core.llm_client import LLMClient

router = APIRouter(prefix="/api/v1/hallucination", tags=["Hallucination Scoring"])


class HallucinationRequest(BaseModel):
    question: str = Field(..., min_length=1, description="La question posee au LLM")
    llm_response: str = Field(..., min_length=1, description="La reponse generee par le LLM")
    context: Optional[str] = Field(
        default=None,
        description="Document source / contexte (optionnel, pour la verification d'ancrage)",
    )
    check_facts: bool = Field(
        default=False,
        description="Activer la verification factuelle (plus lent, necessite LLM)",
    )


class HallucinationResponse(BaseModel):
    overall_score: float
    reliability: float
    consistency: float
    groundedness: float
    factuality: float
    verdict: str
    details: dict


@router.post("/score", response_model=HallucinationResponse)
async def score_hallucination(request: HallucinationRequest):
    """
    Calcule un score d'hallucination pour une reponse de LLM.

    - overall_score: 0.0 (fiable) a 1.0 (hallucination certaine)
    - verdict: RELIABLE, UNCERTAIN, ou LIKELY_HALLUCINATED

    En mode offline (sans cle API LLM), utilise uniquement
    l'analyse locale (embeddings + heuristiques).
    """
    from app.config import get_settings

    settings = get_settings()
    llm_client = None

    # Tenter de creer un client LLM si une cle est configuree
    if settings.OPENAI_API_KEY or settings.ANTHROPIC_API_KEY:
        try:
            llm_client = LLMClient()
        except Exception:
            llm_client = None

    if llm_client and (request.check_facts or settings.OPENAI_API_KEY):
        try:
            scorer = HallucinationScorer(llm_client)
            result = await scorer.score(
                question=request.question,
                llm_response=request.llm_response,
                context=request.context,
                check_facts=request.check_facts,
            )
            return HallucinationResponse(
                overall_score=result.overall_score,
                reliability=result.reliability,
                consistency=result.consistency,
                groundedness=result.groundedness,
                factuality=result.factuality,
                verdict=result.verdict,
                details=result.details,
            )
        except Exception:
            pass

    # Mode offline : analyse locale sans appel LLM
    from app.modules.hallucination.strategies import GroundednessChecker
    import re

    # Heuristiques locales
    response_lower = request.llm_response.lower()
    question_lower = request.question.lower()

    # 1. Coherence basique : la reponse est-elle liee a la question ?
    q_words = set(re.findall(r'\w+', question_lower)) - {"le", "la", "les", "de", "du", "des", "un", "une", "est", "a", "the", "is", "what", "who", "how", "when", "where"}
    r_words = set(re.findall(r'\w+', response_lower))
    overlap = len(q_words & r_words) / max(len(q_words), 1)
    consistency_score = min(0.5 + overlap * 0.5, 1.0)

    # 2. Groundedness : si contexte fourni, comparer par mots
    groundedness_score = 1.0
    if request.context:
        ctx_words = set(re.findall(r'\w+', request.context.lower()))
        r_content_words = r_words - {"le", "la", "les", "de", "du", "un", "une", "the", "a", "is"}
        if r_content_words:
            grounded = len(r_content_words & ctx_words) / len(r_content_words)
            groundedness_score = min(grounded + 0.3, 1.0)

    # 3. Indicateurs d'hallucination
    hedging_phrases = ["i think", "probably", "might be", "i believe", "not sure", "je pense", "peut-etre", "probablement"]
    has_hedging = any(p in response_lower for p in hedging_phrases)
    factuality_score = 0.7 if has_hedging else 0.85

    # Longueur suspecte (reponses tres longues a des questions courtes)
    length_ratio = len(request.llm_response) / max(len(request.question), 1)
    if length_ratio > 20:
        factuality_score -= 0.1

    # Score pondere
    weights = {"consistency": 0.3, "groundedness": 0.4, "factuality": 0.3}
    if not request.context:
        weights = {"consistency": 0.5, "groundedness": 0.0, "factuality": 0.5}

    reliability = (
        consistency_score * weights["consistency"]
        + groundedness_score * weights["groundedness"]
        + factuality_score * weights["factuality"]
    )
    hallucination_score = round(1.0 - reliability, 3)

    if hallucination_score < 0.3:
        verdict = "RELIABLE"
    elif hallucination_score < 0.6:
        verdict = "UNCERTAIN"
    else:
        verdict = "LIKELY_HALLUCINATED"

    return HallucinationResponse(
        overall_score=hallucination_score,
        reliability=round(reliability, 3),
        consistency=round(consistency_score, 3),
        groundedness=round(groundedness_score, 3),
        factuality=round(factuality_score, 3),
        verdict=verdict,
        details={
            "mode": "offline_heuristic",
            "note": "Analyse locale sans appel LLM. Configurez OPENAI_API_KEY pour le mode complet.",
        },
    )
