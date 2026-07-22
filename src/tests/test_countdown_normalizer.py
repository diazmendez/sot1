from src.normalizers.countdown import normalize_countdown_answer


def test_countdown_correct_expression():
    result = normalize_countdown_answer(
        expression="(30 - 25 + 3) * 4",
        target=32,
        numbers=[25, 30, 3, 4],
    )

    assert result.normalizable is True
    assert result.is_correct is True


def test_countdown_wrong_value():
    result = normalize_countdown_answer(
        expression="(30 - 25 + 4) * 3",
        target=32,
        numbers=[25, 30, 3, 4],
    )

    assert result.normalizable is True
    assert result.is_correct is False


def test_countdown_missing_number():
    result = normalize_countdown_answer(
        expression="(30 - 25) * 4",
        target=32,
        numbers=[25, 30, 3, 4],
    )

    assert result.normalizable is True
    assert result.is_correct is False


def test_countdown_invalid_expression():
    result = normalize_countdown_answer(
        expression="the answer is 32",
        target=32,
        numbers=[25, 30, 3, 4],
    )

    assert result.normalizable is False
    assert result.is_correct is False