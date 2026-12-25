"""Pick the cheapest *canonically equivalent* Unicode encoding of a text for a tokenizer.

All outputs satisfy NFC(out) == NFC(in): same characters, different code points.

- nfc(text):           NFC, but leaves singleton decompositions alone, so e.g. the
                       Japanese name variant U+FA19 is not silently replaced by U+795E.
- whole_nukta(text):   nfc(text) with the 19 Indic nukta letters that Unicode's
                       composition exclusions make NFC split put back into one code point.
- cheapest(text, count): cheapest of input / nfc / whole_nukta (ties -> NFC).
                       Never costs more tokens than the input.
"""
import re
import sys
import unicodedata as ud

_BLOCKS = ((0x0900, 0x097F), (0x0980, 0x09FF), (0x0A00, 0x0A7F), (0x0B00, 0x0B7F))


def _excluded(ch):
    d = ud.decomposition(ch)
    return bool(d) and not d.startswith("<") and len(d.split()) == 2 and ud.normalize("NFC", ch) != ch


RECOMPOSE = {ud.normalize("NFD", chr(c)): chr(c)
             for lo, hi in _BLOCKS for c in range(lo, hi + 1) if _excluded(chr(c))}
_RE = re.compile("|".join(map(re.escape, RECOMPOSE)))
_SINGLETONS = "".join(
    chr(c) for c in range(sys.maxunicode + 1)
    if (d := ud.decomposition(chr(c))) and not d.startswith("<") and len(d.split()) == 1)
_SPLIT = re.compile("([" + re.escape(_SINGLETONS) + "])")


def nfc(text):
    if ud.is_normalized("NFC", text):
        return text
    return "".join(p if i % 2 else ud.normalize("NFC", p) for i, p in enumerate(_SPLIT.split(text)))


def whole_nukta(text):
    return _RE.sub(lambda m: RECOMPOSE[m.group()], nfc(text))


def cheapest(text, count):
    """count: callable str -> number of tokens."""
    return min(dict.fromkeys((nfc(text), whole_nukta(text), text)), key=count)


if __name__ == "__main__":  # stdin -> stdout, NFC with singletons kept
    sys.stdin.reconfigure(encoding="utf-8", newline="")
    sys.stdout.reconfigure(encoding="utf-8", newline="")
    sys.stdout.write(nfc(sys.stdin.read()))
