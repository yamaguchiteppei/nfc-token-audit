import csv, os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "text.color": "#191919", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#191919", "axes.edgecolor": "#cccccc"})
R = [r for r in csv.DictReader(open("results/tokens.csv", encoding="utf-8")) if r["corpus"] == "NTREX-128"]
T = [("llama3_2", "Llama 3"), ("gptoss", "o200k (GPT)"), ("gemma3", "Gemma 3"), ("deepseek_v4", "DeepSeek V3/V4"), ("mistral_nemo", "Mistral Tekken")]
g = {(r["lang"], r["tokenizer"]): r for r in R}
fig, ax = plt.subplots(1, 3, figsize=(10, 3.3), sharey=True, sharex=True, layout="constrained")
for a, (l, n) in zip(ax, (("ben", "Bengali"), ("hin", "Hindi"), ("pan", "Punjabi"))):
    for y, (k, _) in enumerate(T):
        r = g[l, k]; v, lo, hi = (float(r[c]) for c in ("nfc_vs_whole_pct", "nfc_whole_lo", "nfc_whole_hi"))
        a.plot([lo, hi], [y, y], color="#257de0", lw=2); a.plot(v, y, "o", ms=8, color="#257de0", mec="white", mew=1.5)
        a.annotate(f"{v:+.1f}%", (v, y), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=9, bbox=dict(fc="white", ec="none", pad=1))
    a.axvline(0, color="#999999", lw=1); a.set_title(n, loc="left", fontweight="bold"); a.grid(axis="x", color="#eeeeee"); a.set_axisbelow(True)
    a.tick_params(length=0); a.set_xlim(-11, 5); a.set_xticks([-8, -4, 0, 4]); a.set_ylim(4.6, -.7)
ax[0].set_yticks(range(5), [n for _, n in T])
fig.supxlabel("Extra tokens for NFC (split) vs one-code-point nukta letters; right of 0 = NFC costs more. Bars: 95% CI", fontsize=9, color="#666666")
fig.savefig("figures/nukta_direction.png", dpi=170)
L = [("yor", "Yoruba"), ("ben", "Bengali"), ("pan", "Punjabi"), ("hin", "Hindi")]
fig, ax = plt.subplots(1, 4, figsize=(10, 3.1), sharey=True, sharex=True, layout="constrained")
for a, (l, n) in zip(ax, L):
    v = [float(g[l, k]["nfc_vs_raw_pct"]) for k, _ in T]
    a.barh(range(5), v, height=.55, color="#257de0"); a.axvline(0, color="#999999", lw=1)
    for y, x in enumerate(v): a.annotate(f"{x:+.1f}%", (max(x, 0), y), xytext=(4, 0), textcoords="offset points", va="center", fontsize=9)
    a.set_title(n, loc="left", fontweight="bold"); a.tick_params(length=0); a.set_xlim(-31, 10); a.set_xticks([-20, -10, 0]); a.grid(axis="x", color="#eeeeee"); a.set_axisbelow(True)
ax[0].set_yticks(range(5), [n for _, n in T]); ax[0].invert_yaxis()
fig.supxlabel("Token change when the NTREX-128 text as published is converted to NFC (left of 0 = fewer tokens)", fontsize=9, color="#666666")
fig.savefig("figures/nfc_vs_raw.png", dpi=170)
