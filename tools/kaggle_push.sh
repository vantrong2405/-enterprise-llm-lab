#!/bin/sh
# Push one customer's training set to Kaggle and start the training kernel (the same train/train.py for every customer).
#   tools/kaggle_push.sh data   <customer dir> <dataset slug>      e.g. customers/tomosia-vn llm-rnd-tomosia-vn
#   tools/kaggle_push.sh kernel <kernel metadata dir>              e.g. train/tomosia-vn   (copies train/train.py next to the metadata)
# Needs KAGGLE_API_TOKEN (the repo's kaggle CLI is .venv/bin/kaggle).
set -e
cd "$(dirname "$0")/.."
K=.venv/bin/kaggle
tmp=$(mktemp -d)
case "$1" in
  data)
    cp "$2/build/train.jsonl" "$2/build/exam.jsonl" "$2/build/system.txt" "$tmp/"
    owner=${KAGGLE_OWNER:-trongdn2405}
    printf '{"title": "%s", "id": "%s/%s", "licenses": [{"name": "other"}]}\n' "$3" "$owner" "$3" > "$tmp/dataset-metadata.json"
    if $K datasets status "$owner/$3" >/dev/null 2>&1; then $K datasets version -p "$tmp" -m "data $(date +%H:%M)" --dir-mode skip
    else $K datasets create -p "$tmp" --dir-mode skip; fi ;;
  kernel)
    cp train/train.py "$2/kernel-metadata.json" "$tmp/"
    $K kernels push -p "$tmp" ;;
  *) echo "usage: see header"; exit 1 ;;
esac
rm -rf "$tmp"
