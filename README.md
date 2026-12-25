# nfc-token-audit

**同じ文字なのに、LLMのトークン数が変わる。Unicode正規化（NFC）は本当に最善か？ 127言語 × 5種のトークナイザーで検証**

[English summary below](#english-summary)

## 背景

`é` や `が` のような文字は、Unicodeでは複数の符号化で表せます。画面上は同じでもバイト列が違うため、LLMのトークン数、つまり料金・速度・一度に読める文章量が変わります。英語ではほとんど起きず、負担は他の言語の利用者に偏ります。

「分解形（NFD）は高くつくのでNFCに直すべき」という指摘は既にあります（[先行研究](#先行研究と本研究の位置づけ)）。本研究は、その次の問いを扱います。

> **NFCに直せば、どの言語・どのトークナイザーでも損をしないのか？**

## 結果

1. **NFCは既定値として妥当。** 635の組（127言語 × 5トークナイザー）のうち616では、公開されている対訳文をNFCにしても変化は±0.1%以内でした。13組で0.1%を超えて減り、6組で0.1%を超えて増えました。増加は最大1.4%です。
2. **ヨルバ語のデータでは大きな差。** NTREX-128のヨルバ語は66%の行がNFCではなく、NFCに直すだけでトークンが**10〜28%**減りました。ただしこれはデータの作られ方によります。他の3つのヨルバ語コーパスでは、差は0〜0.3%でした。
3. **例外はベンガル語とパンジャブ語。** ヌクタ付き文字（`য়` `ड़` など19字）は、Unicodeの「合成除外」規則により、NFCにすると逆に2つのコードポイントに分かれます。この損得は**トークナイザーによって逆転**します。ベンガル語では、NFCは1文字のままの形と比べてLlama 3で2.7%増、Mistral Tekkenで8.6%減でした。
4. **全言語に効く単一の「最安の正規化」はなかった。** このため、同梱の `cheapest()` は対象のトークナイザーで実際に数えて選びます。

![NFC vs raw](figures/nfc_vs_raw.png)
![Nukta](figures/nukta_direction.png)

### 仮説が外れた点

当初は「インド系文字ではNFCが常に損をするので、常に1文字の形へ戻せばよい」と予想していました。測定の結果、これは誤りでした。常に戻すと、Mistral Tekkenのベンガル語ではNFCより9%ほど高くなります。

### その他の観察

- **NFDの割増。** 5種の平均で、韓国語は約7.3倍、ベトナム語は約2.5倍、日本語は約1.25倍になりました。割増が10%以上の言語は41あります。方向は既報と一致します。
- **ビルマ語。** NTREX-128のビルマ語は、標準のUnicodeではなく旧式のZawgyi符号化でした（1,997行中1,975行に標準では起こらない並びがあります）。[burmese-token](https://github.com/Morris-Zin/burmese-token) が先に報告しており、本研究は独立した確認です。主分析からは除外しました。標準Unicodeの世界人権宣言（91行のみ）では、NFCによる記号の並べ替えだけで−7.5%（Gemma 3）から+2.0%（DeepSeek）まで変わりました。
- **日本の人名用字。** NFCは `神`（U+FA19）を `神`（U+795E）に置き換え、元に戻せません。Qwen3とCommand R+のトークナイザーは内部でNFCを行うため、両者を区別できません。同梱の `nfc()` はこの種の文字を保護します。

## 使い方

`canonform.py` は標準ライブラリだけで動きます。

```python
from canonform import nfc, cheapest

text = nfc(text)                  # 迷ったらこれ（人名用の異体字は保護）
text = cheapest(text, count)      # count は「文字列 → トークン数」の関数
```

`cheapest()` は入力・NFC・ヌクタ合成形のうち最も安いものを返すので、数えた文字列の単位では入力より高くなりません。出力は常に入力と正準等価です。NTREX-128に行単位で適用すると、NFCと比べてベンガル語で0.01〜2.6%、パンジャブ語で0.01〜1.5%の追加削減でした。

検索や文字列照合にも使う文章では、差が小さいので `nfc()` に統一するほうが安全です。

## 再現

```bash
pip install -r requirements.txt     # 他に curl, unzip, npm が必要
bash scripts/fetch_data.sh          # 約20秒
python scripts/run.py               # CPU 2コアで約9分
python scripts/burmese.py
python scripts/check_cheapest.py
python scripts/summarize.py         # README の主な数値を表示
python scripts/figures.py
python -m pytest tests
```

- **データ:** NTREX-128（1,997文、123文書）、世界人権宣言（NLTK `udhr2`）、Universal Dependencies、MasakhaNEWS。本リポジトリには再配布していません。
- **トークナイザー:** o200k（GPT-4o/5、gpt-oss）、Gemma 3、Llama 3、DeepSeek V3/V4、Mistral Tekken。Qwen3とCommand R+は内部でNFCを行うため別扱いです。npmの `@lenml/tokenizer-*` 3.7.2を使い、o200kは `gpt-tokenizer` とID列が、Tekkenは `mistral-common` とトークン数が、1,350行すべてで一致しました。Gemma・Llama・DeepSeek・Qwen・Command R+は公式配布物と照合できていません。ハッシュ値は `results/tokenizer_hashes.csv` にあります。
- **信頼区間:** 文書単位のブートストラップ（5,000回）による95%区間。多重比較の補正はしていません。

## 限界

- **測ったのはトークン数だけです。** モデルを動かしていないので、回答の質への影響は分かりません。安い形が、モデルの学習データで珍しい形である可能性もあります。
- NTREX-128は翻訳されたニュースです。符号化の割合は翻訳者の入力環境を反映し、日常の文章の割合とは限りません。
- ヒンディー語の差は0.6%以下と小さく、コーパスによって符号が変わる場合があります。
- UD Bengali-BRUは56文、世界人権宣言は90行前後しかなく、参考値です。
- ClaudeとGeminiの現行トークナイザーは対象外です。
- ベンダ語では一部のトークナイザーでNFDのほうが安くなりました（最大2.5%）。原因は未調査です。

## 先行研究と本研究の位置づけ

- 言語間のトークン数格差: [Petrov et al. 2023](https://arxiv.org/abs/2305.15425)、[Ahia et al. 2023](https://par.nsf.gov/servlets/purl/10520145)
- NFCとNFDのトークン数の差: [kidkender（ベトナム語ほか）](https://dev.to/kidkender/two-visually-identical-strings-3x-the-llm-token-bill-the-nfc-vs-nfd-trap-3444)、[multilingual-tokenization-lab](https://github.com/afamoti/multilingual-tokenization-lab)
- 合成除外によるベンガル文字の問題: [bangla-normalize](https://github.com/JehadurRE/bangla-normalize) など

本研究が加えたのは、公開データそのままの状態からNFCへ直した場合の損得を127言語で測ったことと、合成除外の損得がトークナイザーによって逆転することを示した点です。簡単な文献検索では同じ測定は見つかりませんでしたが、網羅的な調査ではありません。査読も受けていません。

## English summary

**Same characters, different token bill: is NFC always the right fix?** Tested on 127 languages × 5 tokenizers that do not normalise input.

- **NFC is a sound default.** In 616 of 635 language–tokenizer pairs, converting NTREX-128 text as published to NFC changes token counts by at most 0.1%. It saves more than that in 13 pairs and costs more in 6 (worst: +1.4%).
- **Yoruba in NTREX-128 is 66% non-NFC by line**; NFC cuts its tokens by 10–28%. This is a property of that file: three other Yoruba corpora show 0–0.3%.
- **The exception is Indic nukta letters**, which NFC *splits* because of Unicode's composition exclusions. The effect **reverses across tokenizers**: for Bengali, NFC costs +2.7% on Llama 3 but −8.6% on Mistral Tekken, relative to the one-code-point form. Our initial hypothesis, that recomposing always helps, was wrong.
- `canonform.cheapest(text, count)` therefore picks the cheapest canonically equivalent form by counting.
- NTREX-128 Burmese is Zawgyi-encoded (first reported by [burmese-token](https://github.com/Morris-Zin/burmese-token)) and is excluded.

**Limits:** token counts only, no model was run, so the effect on output quality is unknown. Not peer reviewed.

## License

Code: MIT, Copyright (c) 2026 山口哲平. Downloaded corpora and tokenizers keep their own licences (NTREX-128: CC BY-SA 4.0).

This study was carried out by Claude (Anthropic) at the repository owner's request, including design, code, analysis and text.
