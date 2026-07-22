from src.normalizers.bbh import normalize_bbh_multiple_choice, normalize_web_of_lies


def test_bbh_multiple_choice_correct():
    result = normalize_bbh_multiple_choice("A", "A")
    assert result.normalizable is True
    assert result.is_correct is True


def test_bbh_multiple_choice_ambiguous():
    result = normalize_bbh_multiple_choice("A or B", "A")
    assert result.normalizable is False


def test_web_of_lies_yes_correct():
    result = normalize_web_of_lies("yes", "yes")
    assert result.normalizable is True
    assert result.is_correct is True


def test_web_of_lies_true_maps_to_yes():
    result = normalize_web_of_lies("true", "yes")
    assert result.normalizable is True
    assert result.is_correct is True


def test_web_of_lies_ambiguous():
    result = normalize_web_of_lies("yes and no", "yes")
    assert result.normalizable is False