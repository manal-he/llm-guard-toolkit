import re
import unicodedata


def normalize_text(text: str) -> str:
    """Normalise un texte pour l'analyse."""
    # Normalisation Unicode
    text = unicodedata.normalize("NFKC", text)
    # Supprimer les zero-width characters
    text = re.sub(r"[\u200b\u200c\u200d\u200e\u200f\ufeff]", "", text)
    # Normaliser les espaces
    text = re.sub(r"\s+", " ", text).strip()
    return text


def truncate_text(text: str, max_length: int = 500) -> str:
    """Tronque un texte a une longueur maximale."""
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


def count_tokens_approx(text: str) -> int:
    """Estimation approximative du nombre de tokens (~4 chars par token)."""
    return len(text) // 4
