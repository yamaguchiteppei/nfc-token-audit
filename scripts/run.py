"""Token cost of canonically equivalent encodings of the same text."""
import csv, glob, hashlib, json, os, sys, unicodedata as ud
import numpy as np
from tokenizers import Tokenizer
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT); os.chdir(ROOT)
from canonform import RECOMPOSE, whole_nukta

TOK = {"gptoss": "o200k (GPT-4o/5, gpt-oss)", "gemma3": "Gemma 3", "llama3_2": "Llama 3",
       "deepseek_v4": "DeepSeek V3/V4", "mistral_nemo": "Mistral Tekken",
       "qwen3": "Qwen3", "command_r_plus": "Command R+"}
BUILTIN_NFC = {"qwen3", "command_r_plus"}
FORMS = {"raw": lambda s: s, "nfc": lambda s: ud.normalize("NFC", s),
         "nfd": lambda s: ud.normalize("NFD", s), "whole": whole_nukta}


def write(name, rows):
    with open(f"results/{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)


def load(name, strip=False):
    p = f"data/tok/{name}/tokenizer.json"
    if not strip: return Tokenizer.from_file(p)
    j = json.load(open(p, encoding="utf-8")); j["normalizer"] = None
    return Tokenizer.from_str(json.dumps(j))


def counts(t, lines):
    return np.array([len(e.ids) for e in t.encode_batch(lines, add_special_tokens=False)])


def corpora():
    for f in sorted(glob.glob("data/ntrex/*.txt")):
        yield "NTREX-128", os.path.basename(f)[:-4], open(f, encoding="utf-8").read().split("\n")[:1997]
    for l in ("ben", "hin", "pan", "yor"):
        yield "UDHR", l, [x for x in open(f"data/udhr/udhr2/{l}.txt", encoding="utf-8").read().split("\n") if x.strip()]
    for n in ("hin_pud", "hin_hdtb", "ben_bru", "yor_ytb"):
        yield "UD " + n[4:].upper(), n[:3], [x[9:].rstrip("\n") for x in open(f"data/ext/{n}.conllu", encoding="utf-8") if x.startswith("# text = ")]
    yield "MasakhaNEWS", "yor", [l.rstrip("\n").replace("\t", " ") for l in open("data/ext/masnews_yor.tsv", encoding="utf-8")][1:]


docs = [x.strip() for x in open("data/DOCUMENT_IDS.tsv", encoding="utf-8")][:1997]
_, doc = np.unique(docs, return_inverse=True); D = doc.max() + 1
rng = np.random.default_rng(0); W = rng.multinomial(D, np.ones(D) / D, size=5000)


def ci(a, b):
    A, B = np.bincount(doc, a, D), np.bincount(doc, b, D)
    return np.percentile((W @ A) / (W @ B) - 1, [2.5, 97.5]) * 100


T = {k: load(k) for k in TOK}
C = list(corpora()); out, prev = [], []
for corp, lang, L in C:
    F = {k: [f(x) for x in L] for k, f in FORMS.items()}
    assert all(ud.normalize("NFC", a) == b for a, b in zip(F["whole"], F["nfc"]))
    prev.append(dict(corpus=corp, lang=lang, lines=len(L),
        pct_not_nfc=round(100 * np.mean([a != b for a, b in zip(L, F["nfc"])]), 2),
        nukta_whole=sum(x.count(c) for x in L for c in RECOMPOSE.values()),
        nukta_split=sum(x.count(c) for x in L for c in RECOMPOSE)))
    for k in TOK:
        n = {f: counts(T[k], F[f]) for f in FORMS}; s = {f: int(v.sum()) for f, v in n.items()}
        r = dict(corpus=corp, lang=lang, tokenizer=k, **s,
                 nfc_vs_whole_pct=round(100 * (s["nfc"] / s["whole"] - 1), 3),
                 nfc_vs_raw_pct=round(100 * (s["nfc"] / s["raw"] - 1), 3),
                 whole_vs_raw_pct=round(100 * (s["whole"] / s["raw"] - 1), 3),
                 nfd_vs_nfc_pct=round(100 * (s["nfd"] / s["nfc"] - 1), 3), nfc_whole_lo="", nfc_whole_hi="", nfc_raw_lo="", nfc_raw_hi="")
        if corp == "NTREX-128":
            r["nfc_whole_lo"], r["nfc_whole_hi"] = np.round(ci(n["nfc"], n["whole"]), 3)
            r["nfc_raw_lo"], r["nfc_raw_hi"] = np.round(ci(n["nfc"], n["raw"]), 3)
        out.append(r)
write("tokens", out); write("prevalence", prev)

# How is each letter represented in the vocabularies? (byte-level + sentencepiece)
b = [*range(33, 127), *range(161, 173), *range(174, 256)]; m = {x: chr(x) for x in b}; e = 0
for x in range(256):
    if x not in m: m[x] = chr(256 + e); e += 1
inv = {v: k for k, v in m.items()}
voc = []
for k in TOK:
    V, S = [], load(k, True)
    for t in T[k].get_vocab():
        try: V.append(t if k == "gemma3" else bytes(inv[c] for c in t).decode("utf-8", "ignore"))
        except KeyError: V.append(t)
    for dec, ch in RECOMPOSE.items():
        voc.append(dict(tokenizer=k, letter=ch, codepoint=f"U+{ord(ch):04X}",
            vocab_with_whole=sum(ch in t for t in V), vocab_with_split=sum(dec in t for t in V),
            tokens_whole=len(S.encode(ch, add_special_tokens=False).ids),
            tokens_split=len(S.encode(dec, add_special_tokens=False).ids)))
write("letters", voc)

# Counterfactual: tokenizers with NFC baked in, normaliser removed
cf = []
for k in sorted(BUILTIN_NFC):
    t = load(k, True)
    for corp, lang, L in C:
        if lang in ("ben", "hin", "pan", "yor", "vie", "ory", "nep", "mar"):
            a, c = counts(t, [FORMS["nfc"](x) for x in L]).sum(), counts(t, [whole_nukta(x) for x in L]).sum()
            cf.append(dict(tokenizer=k, corpus=corp, lang=lang, nfc=int(a), whole=int(c), nfc_vs_whole_pct=round(100 * (a / c - 1), 3)))
write("counterfactual_builtin_nfc", cf)
write("tokenizer_hashes", [dict(tokenizer=k, name=TOK[k], sha256=hashlib.sha256(open(f"data/tok/{k}/tokenizer.json", "rb").read()).hexdigest()) for k in TOK])
