from mitra.speech.recognition import contains_wake_phrase


def test_wake_phrase_is_case_and_punctuation_insensitive():
    assert contains_wake_phrase("Hey, MITRA! open the browser")
    assert not contains_wake_phrase("Mitra, please help")
    assert not contains_wake_phrase("hey mitrax")
