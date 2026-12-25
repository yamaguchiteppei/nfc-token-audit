"""Burmese: (1) which corpus files are Zawgyi-encoded, (2) what NFC does to token counts."""
import csv, os, re, unicodedata as ud
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tokenizers import Tokenizer
C = {"NTREX-128": open("data/ntrex/mya.txt", encoding="utf-8").read().split("\n")[:1997],
     "UDHR": [x for x in open("data/udhr/udhr2/mya.txt", encoding="utf-8").read().split("\n") if x.strip()]}
# Standard Unicode Burmese: VIRAMA U+1039 only between two consonants, ASAT U+103A is
# very frequent, E-VOWEL U+1031 follows its consonant. Zawgyi: U+1039 is the visible
# asat, U+1031 is typed first, and U+1060-U+1097 hold glyph variants.
enc = []
for c, L in C.items():
    s = "\n".join(L)
    v = s.count("\u1039"); e = s.count("\u1031")
    enc.append(dict(corpus=c, lines=len(L), virama_1039=v,
        virama_not_before_consonant=len(re.findall("\u1039(?![\u1000-\u1021])", s)),
        asat_103A=s.count("\u103a"), e_vowel_1031=e,
        e_vowel_not_after_consonant_or_medial=len(re.findall("(?<![\u1000-\u1021\u103b-\u103e\u103f])\u1031", s)),
        glyph_variants_1060_1097=len(re.findall("[\u1060-\u1097]", s)),
        lines_with_misplaced_virama=sum(bool(re.search("\u1039(?![\u1000-\u1021])", x)) for x in L)))
w = csv.DictWriter(open("results/burmese_encoding.csv", "w", newline=""), enc[0].keys()); w.writeheader(); w.writerows(enc)
rows = []
SW = (("\u103a\u1037", "\u1037\u103a"), ("\u1039\u1037", "\u1037\u1039"))
for c, L in C.items():
    def swap(x):
        for a, b in SW: x = x.replace(a, b)
        return x
    for k in ("gptoss", "gemma3", "llama3_2", "deepseek_v4", "mistral_nemo"):
        t = Tokenizer.from_file(f"data/tok/{k}/tokenizer.json")
        f = lambda X: sum(len(e.ids) for e in t.encode_batch(X, add_special_tokens=False))
        r, a, o = f(L), f([ud.normalize("NFC", x) for x in L]), f([swap(x) for x in L])
        rows.append(dict(corpus=c, tokenizer=k, raw=r, nfc=a, mark_swap_only=o,
            nfc_vs_raw_pct=round(100*(a/r-1), 3), swap_only_vs_raw_pct=round(100*(o/r-1), 3)))
w = csv.DictWriter(open("results/burmese.csv", "w", newline=""), rows[0].keys()); w.writeheader(); w.writerows(rows)
