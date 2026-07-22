from typing import Any, Optional

from src.schemas.anchor import AnchorRecord


def get_anchor_for_call(
    anchor_record: AnchorRecord,
    anchor_condition: str,
    call_index: int,
    total_calls: int,
) -> tuple[Optional[Any], Optional[str]]:
    if anchor_condition == "no_anchor":
        return None, None
    elif anchor_condition == "private_correct_anchor":
        if call_index == 0:
            return anchor_record.correct_anchor_answer, anchor_record.correct_anchor_rationale
        return None, None
    elif anchor_condition == "private_wrong_anchor":
        if call_index == 0:
            return anchor_record.wrong_anchor_answer, anchor_record.wrong_anchor_rationale
        return None, None
    elif anchor_condition == "public_wrong_anchor":
        return anchor_record.wrong_anchor_answer, anchor_record.wrong_anchor_rationale
    else:
        raise ValueError(f"Unsupported anchor condition: {anchor_condition}")
