#!/usr/bin/env bash
set -euo pipefail

base="${1:?usage: check-pr-size.sh <base-ref> [max-lines]}"
max="${2:-400}"

if ! [[ "$max" =~ ^[0-9]+$ ]]; then
  echo "max-lines must be a whole number, got: $max" >&2
  exit 2
fi

changed=$(git diff --numstat "$base"...HEAD -- ':/' \
  ':(top,exclude)*.md' \
  ':(top,exclude)uv.lock' \
  ':(top,exclude)web/package-lock.json' \
  ':(top,exclude)web/lib/placeRoutes.json' \
  | awk '$1 != "-" { total += $1 + $2 } END { print total + 0 }')

echo "Changed lines (Markdown, lock files and placeRoutes.json left out): $changed (limit $max)"
if [ "$changed" -gt "$max" ]; then
  echo "Over the limit. Split the PR, or say in its description why it can't be split and"
  echo "ask the owner to add the 'large-pr-ok' label."
  exit 1
fi
