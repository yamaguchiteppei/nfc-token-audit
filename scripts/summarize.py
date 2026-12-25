"""Prints every number quoted in the README from results/*.csv."""
import collections, csv, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
rd = lambda n: list(csv.DictReader(open(f"results/{n}.csv", encoding="utf-8")))
F = float; R = rd("tokens")
# NTREX Burmese is Zawgyi-encoded (see burmese_encoding.csv), so it is excluded.
N = [r for r in R if r["corpus"] == "NTREX-128" and r["lang"] != "mya" and r["tokenizer"] not in ("qwen3", "command_r_plus")]
langs = sorted({r["lang"] for r in N})
print("languages", len(langs), "cells", len(N))
print("\nNFC cheaper than raw by >0.1%:")
for r in N:
    if F(r["nfc_vs_raw_pct"]) < -.1: print(" ", r["lang"], r["tokenizer"], r["nfc_vs_raw_pct"], r["nfc_raw_lo"], r["nfc_raw_hi"])
print("\nNFC dearer than raw by >0.1%:")
for r in N:
    if F(r["nfc_vs_raw_pct"]) > .1: print(" ", r["lang"], r["tokenizer"], r["nfc_vs_raw_pct"], r["nfc_raw_lo"], r["nfc_raw_hi"])
print("\ncells within 0.1%:", sum(abs(F(r["nfc_vs_raw_pct"])) <= .1 for r in N))
print("NFD cheaper than NFC (<-0.05%):", [(r["lang"], r["tokenizer"], r["nfd_vs_nfc_pct"]) for r in N if F(r["nfd_vs_nfc_pct"]) < -.05])
m = collections.defaultdict(list)
for r in N: m[r["lang"]].append(F(r["nfd_vs_nfc_pct"]))
mean = sorted(((sum(v) / 5, k) for k, v in m.items()), reverse=True)
print("mean NFD penalty >=10%:", sum(a >= 10 for a, _ in mean), " >=50%:", sum(a >= 50 for a, _ in mean))
print("top:", [(k, round(a)) for a, k in mean[:10]])
print("\nNFC vs whole-nukta form:")
for r in R:
    if r["lang"] in ("ben", "hin", "pan") and r["tokenizer"] not in ("qwen3", "command_r_plus"):
        print(" ", r["corpus"], r["lang"], r["tokenizer"], r["nfc_vs_whole_pct"], r["nfc_whole_lo"], r["nfc_whole_hi"])
print("\nYoruba outside NTREX, NFC vs raw:", [(r["corpus"], r["tokenizer"], r["nfc_vs_raw_pct"]) for r in R if r["lang"] == "yor" and r["corpus"] != "NTREX-128"])
print("\nnon-NFC lines >1%:", [(r["corpus"], r["lang"], r["pct_not_nfc"]) for r in rd("prevalence") if F(r["pct_not_nfc"]) > 1])
print("NTREX files with 0 non-NFC lines:", sum(F(r["pct_not_nfc"]) == 0 for r in rd("prevalence") if r["corpus"] == "NTREX-128" and r["lang"] != "mya"))
