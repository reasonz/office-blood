#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
blood check
blood lint *.blood
blood test
blood build office_blood.main --release --opt=z --lto=full -o office_blood_quality
office=${1:-officecli}
for check in bench/integration/check.py bench/word.py bench/corpus.py bench/parity.py; do
    python3 "$check" ./office_blood_quality "$office"
done
python3 bench/pdf/check.py ./office_blood_quality
python3 bench/review.py ./office_blood_quality --schema
