"""Vérifications partagées par les schémas."""

import unicodedata
from collections.abc import Callable
from datetime import timedelta

# Au-delà, une date est sûrement une faute de frappe.
MAX_ADVANCE = timedelta(days=5 * 365)


def normalize_name(name: str) -> str:
    """Forme utilisée pour repérer les doublons : « SQL » et «  sql » sont identiques."""
    return " ".join(unicodedata.normalize("NFKC", name).split()).casefold()


def collapse_spaces(value: object) -> object:
    return " ".join(value.split()) if isinstance(value, str) else value


def reject_nul(value: str) -> str:
    # PostgreSQL refuse ce caractère : mieux vaut une erreur 422 qu'une erreur 500.
    if "\x00" in value:
        raise ValueError("Le texte contient un caractère interdit.")
    return value


def normalized_length(maximum: int) -> Callable[[str], str]:
    """La normalisation peut allonger le texte (« ß » devient « ss ») : on la vérifie aussi."""

    def check(value: str) -> str:
        if not 1 <= len(normalize_name(value)) <= maximum:
            raise ValueError(f"Le texte doit contenir entre 1 et {maximum} caractères.")
        return value

    return check
