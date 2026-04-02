import numpy as np
from typing import Optional

try:
    from sentence_transformers import SentenceTransformer
    from sklearn.metrics.pairwise import cosine_similarity

    HAS_ML = True
except ImportError:
    HAS_ML = False


class SelfConsistencyChecker:
    """
    METHODE 1 : Self-Consistency (Coherence interne)

    On pose la meme question au LLM plusieurs fois (avec temperature > 0
    pour de la variabilite) et on compare les reponses entre elles.
    Si les reponses sont tres differentes, le modele "hesite"
    -> probable hallucination.
    """

    def __init__(self, llm_client, num_samples: int = 5):
        self.llm = llm_client
        self.num_samples = num_samples
        self._embedder = None

    def _load_embedder(self):
        if self._embedder is None and HAS_ML:
            self._embedder = SentenceTransformer("all-MiniLM-L6-v2")

    async def check(self, question: str, original_answer: str) -> dict:
        """
        Genere plusieurs reponses et compare leur coherence.

        Returns:
            {
                "consistency_score": 0.0-1.0 (1.0 = tres coherent),
                "is_likely_hallucination": bool,
                "variance": float,
                "samples": list[str]
            }
        """
        # Generer N reponses alternatives
        samples = []
        for _ in range(self.num_samples):
            response = await self.llm.complete(
                user_message=question,
                temperature=0.7,
                max_tokens=500,
            )
            samples.append(response)

        all_responses = [original_answer] + samples

        if not HAS_ML:
            # Fallback: comparaison basique par mots
            return self._basic_consistency(all_responses)

        self._load_embedder()
        embeddings = self._embedder.encode(all_responses, normalize_embeddings=True)
        sim_matrix = cosine_similarity(embeddings)

        n = len(all_responses)
        upper_triangle = []
        for i in range(n):
            for j in range(i + 1, n):
                upper_triangle.append(sim_matrix[i][j])

        consistency_score = float(np.mean(upper_triangle))
        variance = float(np.var(upper_triangle))

        return {
            "consistency_score": consistency_score,
            "is_likely_hallucination": consistency_score < 0.7,
            "variance": variance,
            "num_samples": self.num_samples,
        }

    def _basic_consistency(self, responses: list[str]) -> dict:
        """Fallback sans ML: comparaison par mots communs."""
        word_sets = [set(r.lower().split()) for r in responses]
        scores = []
        for i in range(len(word_sets)):
            for j in range(i + 1, len(word_sets)):
                intersection = word_sets[i] & word_sets[j]
                union = word_sets[i] | word_sets[j]
                if union:
                    scores.append(len(intersection) / len(union))
        avg = float(np.mean(scores)) if scores else 0.5
        return {
            "consistency_score": avg,
            "is_likely_hallucination": avg < 0.5,
            "variance": float(np.var(scores)) if scores else 0.0,
            "num_samples": len(responses) - 1,
        }


class GroundednessChecker:
    """
    METHODE 2 : Groundedness (Ancrage dans le contexte)

    Verifie si la reponse du LLM est fidele au document source fourni.
    Compare chaque phrase de la reponse avec le contexte pour verifier
    qu'elle en est derivee.
    """

    def __init__(self, llm_client):
        self.llm = llm_client
        self._embedder = None

    def _load_embedder(self):
        if self._embedder is None and HAS_ML:
            self._embedder = SentenceTransformer("all-MiniLM-L6-v2")

    async def check(self, context: str, response: str) -> dict:
        """
        Verifie l'ancrage de la reponse dans le contexte.

        Returns:
            {
                "groundedness_score": 0.0-1.0,
                "ungrounded_sentences": list[str],
                "is_grounded": bool
            }
        """
        response_sentences = [s.strip() for s in response.split(".") if s.strip()]
        context_sentences = [s.strip() for s in context.split(".") if s.strip()]

        if not response_sentences or not context_sentences:
            return {
                "groundedness_score": 0.5,
                "ungrounded_sentences": [],
                "is_grounded": True,
            }

        if not HAS_ML:
            return await self._llm_groundedness_check(context, response_sentences)

        self._load_embedder()
        resp_embeddings = self._embedder.encode(response_sentences, normalize_embeddings=True)
        ctx_embeddings = self._embedder.encode(context_sentences, normalize_embeddings=True)

        sim_matrix = cosine_similarity(resp_embeddings, ctx_embeddings)
        max_similarities = sim_matrix.max(axis=1)

        ungrounded = []
        threshold = 0.5
        for i, (sent, sim) in enumerate(zip(response_sentences, max_similarities)):
            if sim < threshold:
                ungrounded.append(sent)

        groundedness_score = float(np.mean(max_similarities))

        return {
            "groundedness_score": groundedness_score,
            "ungrounded_sentences": ungrounded,
            "is_grounded": groundedness_score >= 0.6,
        }

    async def _llm_groundedness_check(self, context: str, sentences: list[str]) -> dict:
        """Fallback: utilise le LLM pour verifier l'ancrage."""
        prompt = f"""Contexte: {context[:1000]}

Reponse a verifier: {'. '.join(sentences[:10])}

Pour chaque phrase de la reponse, indique si elle est supportee par le contexte.
Reponds en JSON: {{"groundedness_score": 0.0-1.0, "ungrounded_sentences": [], "is_grounded": true/false}}"""

        response = await self.llm.complete(user_message=prompt, temperature=0.0, max_tokens=300)
        import json

        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "groundedness_score": 0.5,
                "ungrounded_sentences": [],
                "is_grounded": True,
            }


class CrossReferenceChecker:
    """
    METHODE 3 : Cross-Reference (Verification factuelle)

    Demande au LLM d'extraire les faits de la reponse, puis verifie
    chaque fait individuellement. Methode la plus couteuse mais la
    plus precise pour les faits verifiables.
    """

    def __init__(self, llm_client):
        self.llm = llm_client

    async def check(self, question: str, response: str) -> dict:
        """
        Extrait et verifie les faits de la reponse.

        Returns:
            {
                "factuality_score": 0.0-1.0,
                "extracted_claims": list,
                "verified_claims": int,
                "total_claims": int
            }
        """
        # Extraire les faits
        extract_prompt = f"""Extrais les affirmations factuelles verifiables de cette reponse.
Reponds UNIQUEMENT en JSON: {{"claims": ["fait 1", "fait 2", ...]}}

Question: {question}
Reponse: {response}"""

        extraction = await self.llm.complete(
            user_message=extract_prompt, temperature=0.0, max_tokens=500
        )

        import json

        try:
            claims_data = json.loads(extraction)
            claims = claims_data.get("claims", [])
        except json.JSONDecodeError:
            claims = []

        if not claims:
            return {
                "factuality_score": 0.5,
                "extracted_claims": [],
                "verified_claims": 0,
                "total_claims": 0,
            }

        # Verifier chaque fait
        verified = 0
        results = []
        for claim in claims[:5]:  # Limiter a 5 faits
            verify_prompt = f"""Verifie si cette affirmation est correcte.
Reponds UNIQUEMENT par "VRAI", "FAUX", ou "INCERTAIN".

Affirmation: {claim}"""

            verdict = await self.llm.complete(
                user_message=verify_prompt, temperature=0.0, max_tokens=20
            )
            verdict_clean = verdict.strip().upper()
            is_verified = "VRAI" in verdict_clean or "TRUE" in verdict_clean
            if is_verified:
                verified += 1
            results.append({"claim": claim, "verdict": verdict_clean, "verified": is_verified})

        score = verified / len(claims) if claims else 0.5

        return {
            "factuality_score": score,
            "extracted_claims": results,
            "verified_claims": verified,
            "total_claims": len(claims),
        }
