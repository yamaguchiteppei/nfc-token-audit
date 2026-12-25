"""cheapest() applied line by line: saving vs raw input and vs plain NFC (NTREX-128)."""
import csv, os, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, ".")
from tokenizers import Tokenizer
from canonform import cheapest, nfc
rows = []
for k in ("gptoss", "gemma3", "llama3_2", "deepseek_v4", "mistral_nemo"):
    t = Tokenizer.from_file(f"data/tok/{k}/tokenizer.json")
    f = lambda s: len(t.encode(s, add_special_tokens=False).ids)
    for l in ("ben", "hin", "pan", "yor"):
        L = open(f"data/ntrex/{l}.txt", encoding="utf-8").read().split("\n")[:1997]
        r, a, c = (sum(map(f, X)) for X in (L, [nfc(x) for x in L], [cheapest(x, f) for x in L]))
        rows.append(dict(lang=l, tokenizer=k, raw=r, nfc=a, cheapest=c, vs_raw_pct=round(100*(c/r-1), 2), vs_nfc_pct=round(100*(c/a-1), 2)))
w = csv.DictWriter(open("results/cheapest.csv", "w", newline=""), rows[0].keys()); w.writeheader(); w.writerows(rows)
