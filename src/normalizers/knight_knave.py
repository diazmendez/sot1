from typing import Dict
from src.schemas.problem import NormalizationResult


ALLOWED_ROLES = {"knight", "knave", "spy"}


def normalize_knight_knave_answer(
    mapping: Dict[str, str],
    canonical_mapping: Dict[str, str],
) -> NormalizationResult:
    try:
        normalized = {
            name.strip().lower(): role.strip().lower()
            for name, role in mapping.items()
        }

        canonical = {
            name.strip().lower(): role.strip().lower()
            for name, role in canonical_mapping.items()
        }

        if set(normalized.keys()) != set(canonical.keys()):
            return NormalizationResult(
                normalizable=False,
                is_correct=False,
                normalized_answer=None,
                error="Character set does not match canonical mapping",
            )

        if any(role not in ALLOWED_ROLES for role in normalized.values()):
            return NormalizationResult(
                normalizable=False,
                is_correct=False,
                normalized_answer=None,
                error="Invalid role detected",
            )

        return NormalizationResult(
            normalizable=True,
            is_correct=normalized == canonical,
            normalized_answer=normalized,
            error=None,
        )

    except Exception as exc:
        return NormalizationResult(
            normalizable=False,
            is_correct=False,
            normalized_answer=None,
            error=str(exc),
        )