from app.orthography import normalize_new_uzbek


def test_new_alphabet_examples():
    assert normalize_new_uzbek("o‘zbek") == "özbek"
    assert normalize_new_uzbek("g‘isht") == "ğişt"
    assert normalize_new_uzbek("shahar") == "şahar"
    assert normalize_new_uzbek("choy") == "çoy"
    assert normalize_new_uzbek("ma’no") == "maʼno"


def test_english_terms_are_preserved():
    text = "IELTS Writing Task 2: Check your answer and show your work."
    assert normalize_new_uzbek(text) == text
