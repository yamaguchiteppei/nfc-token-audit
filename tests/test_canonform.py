import os, random, sys, unicodedata as ud
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from canonform import RECOMPOSE, cheapest, nfc, whole_nukta


def test_table():  # CompositionExclusions.txt: Deva 8, Beng 3, Guru 6, Orya 2
    assert len(RECOMPOSE) == 19


def test_known():
    assert nfc("e\u0301") == "\u00e9"
    assert nfc("\ufa19 e\u0301") == "\ufa19 \u00e9"
    assert nfc("\u09df") == "\u09af\u09bc"
    assert whole_nukta("\u09af\u09bc") == "\u09df"


def test_cheapest():
    assert cheapest("\u09df", len) == "\u09df"
    assert cheapest("\u09df", lambda s: -len(s)) == "\u09af\u09bc"
    assert cheapest("\u09df", lambda s: 1) == "\u09af\u09bc"
    burmese = "\u1019\u103a\u1037"  # typed order; NFC swaps the two marks
    assert nfc(burmese) == "\u1019\u1037\u103a"
    assert cheapest(burmese, lambda s: s != burmese) == burmese


def test_random_strings_equivalent_and_idempotent():
    rng = random.Random(0)
    pool = [chr(c) for c in list(range(0x20, 0x250)) + list(range(0x300, 0x345)) + list(range(0x900, 0xB80))
            + list(range(0x1E00, 0x1F00)) + list(range(0x1100, 0x1200)) + list(range(0xAC00, 0xAC80))
            + list(range(0xFA10, 0xFA30)) + [0x212A, 0x2126]]
    for _ in range(100000):
        s = "".join(rng.choices(pool, k=rng.randint(1, 10)))
        for f in (nfc, whole_nukta):
            o = f(s)
            assert ud.normalize("NFC", o) == ud.normalize("NFC", s)
            assert f(o) == o
