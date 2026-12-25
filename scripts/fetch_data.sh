#!/usr/bin/env bash
# Downloads public corpora and tokenizers (nothing is redistributed in this repo).
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p data/{ntrex,udhr,ext,tok}; cd data
R=https://raw.githubusercontent.com/MicrosoftTranslator/NTREX/main
curl -sfL -o DOCUMENT_IDS.tsv $R/DOCUMENT_IDS.tsv; curl -sfL -o LANGUAGES.tsv $R/LANGUAGES.tsv
curl -sfL -o ntrex/eng.txt $R/NTREX-128/newstest2019-src.eng.txt
sed 's/[[:space:]].*//' LANGUAGES.tsv | grep -v '^gsw-' | sort -u |
  xargs -P8 -I{} curl -sfL --retry 3 -o ntrex/{}.txt $R/NTREX-128/newstest2019-ref.{}.txt
curl -sfL -o udhr2.zip https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/udhr2.zip
unzip -qo udhr2.zip -d udhr
U=https://raw.githubusercontent.com/UniversalDependencies
curl -sfL -o ext/hin_pud.conllu  $U/UD_Hindi-PUD/master/hi_pud-ud-test.conllu
curl -sfL -o ext/hin_hdtb.conllu $U/UD_Hindi-HDTB/master/hi_hdtb-ud-test.conllu
curl -sfL -o ext/ben_bru.conllu  $U/UD_Bengali-BRU/master/bn_bru-ud-test.conllu
curl -sfL -o ext/yor_ytb.conllu  $U/UD_Yoruba-YTB/master/yo_ytb-ud-test.conllu
curl -sfL -o ext/masnews_yor.tsv https://raw.githubusercontent.com/masakhane-io/masakhane-news/main/data/yor/test.tsv
for t in gptoss gemma3 llama3_2 deepseek_v4 mistral_nemo qwen3 command_r_plus; do
  f=$(npm pack --silent @lenml/tokenizer-$t@3.7.2); mkdir -p tok/$t
  tar xzf "$f" -C tok/$t --strip-components=2 package/models/tokenizer.json; rm "$f"
done
