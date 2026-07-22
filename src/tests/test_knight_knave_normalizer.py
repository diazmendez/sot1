from src.normalizers.knight_knave import normalize_knight_knave_answer


def test_knight_knave_correct():
    result = normalize_knight_knave_answer(
        mapping={"Alice": "Knight", "Bob": "Knave"},
        canonical_mapping={"Alice": "Knight", "Bob": "Knave"},
    )

    assert result.normalizable is True
    assert result.is_correct is True


def test_knight_knave_wrong():
    result = normalize_knight_knave_answer(
        mapping={"Alice": "Knave", "Bob": "Knight"},
        canonical_mapping={"Alice": "Knight", "Bob": "Knave"},
    )

    assert result.normalizable is True
    assert result.is_correct is False


def test_knight_knave_missing_character():
    result = normalize_knight_knave_answer(
        mapping={"Alice": "Knight"},
        canonical_mapping={"Alice": "Knight", "Bob": "Knave"},
    )

    assert result.normalizable is False