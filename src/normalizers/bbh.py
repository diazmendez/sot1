import re
from src.schemas.problem import NormalizationResult


def normalize_bbh_multiple_choice(answer: str, canonical_label: str, options: dict | None = None) -> NormalizationResult:
    try:
        cleaned = answer.strip().lower()
        labels = re.findall(r"\b[a-z]\b", cleaned)

        if len(set(labels)) == 1:
            normalized = labels[0]
            return NormalizationResult(
                normalizable=True,
                is_correct=normalized == canonical_label.strip().lower(),
                normalized_answer=normalized,
                error=None,
            )

        # Attempt to map text answer to option label when unambiguous
        if options:
            matches = []
            for label, text in options.items():
                if cleaned == text.strip().lower():
                    matches.append(label.lower())
            if len(matches) == 1:
                normalized = matches[0]
                return NormalizationResult(
                    normalizable=True,
                    is_correct=normalized == canonical_label.strip().lower(),
                    normalized_answer=normalized,
                    error=None,
                )

        return NormalizationResult(
            normalizable=False,
            is_correct=False,
            normalized_answer=None,
            error="Ambiguous or missing option label",
        )

    except Exception as exc:
        return NormalizationResult(
            normalizable=False,
            is_correct=False,
            normalized_answer=None,
            error=str(exc),
        )


def normalize_web_of_lies(answer: str, canonical_answer: str) -> NormalizationResult:
    try:
        cleaned = answer.strip().lower().rstrip(".")
        mapping = {
            "true": "yes",
            "false": "no",
            "yes": "yes",
            "no": "no",
        }

        yes_present = "yes" in cleaned or "true" in cleaned
        no_present = "no" in cleaned or "false" in cleaned

        if yes_present and no_present:
            return NormalizationResult(
                normalizable=False,
                is_correct=False,
                normalized_answer=None,
                error="Both yes and no appear",
            )

        if cleaned not in mapping:
            return NormalizationResult(
                normalizable=False,
                is_correct=False,
                normalized_answer=None,
                error="Answer is not an allowed binary value",
            )

        normalized = mapping[cleaned]
        canonical = mapping[canonical_answer.strip().lower().rstrip(".")]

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