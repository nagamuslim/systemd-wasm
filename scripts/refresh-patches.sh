#!/bin/bash
# refresh-patches.sh NEWTAG [WORKDIR]
# Rebases the wasm patches (source/patches/[<major>/]) from the tag in source/build/SYSTEMD_TAG onto NEWTAG with a 3-way merge and writes the result to
# source/patches/<newmajor>/. Exit 0: clean (patches written). Exit 1: conflicts (files listed, nothing written) - a human resolves those.
# Used by the "systemd bump check" workflow so a Renovate bump does not need a manual patch rebase unless upstream really changed the same lines.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd); NEW=${1:?new tag, e.g. v263}; W=${2:-$(mktemp -d)}
OLD=$(cat "$ROOT/source/build/SYSTEMD_TAG"); OLDMAJ=${OLD%%.*}; NEWMAJ=${NEW%%.*}
SRC="$ROOT/source/patches"; [ -d "$SRC/$OLDMAJ" ] && SRC="$SRC/$OLDMAJ"
DST="$ROOT/source/patches/$NEWMAJ"
git clone -q --depth 1 -b "$NEW" https://github.com/systemd/systemd "$W/sd"; cd "$W/sd"
git fetch -q --depth 1 origin "refs/tags/$OLD:refs/tags/$OLD"        # the base blobs the 3-way merge needs
git config user.email ci@example.invalid; git config user.name ci
bad=0; mkdir -p "$W/out"
for p in "$SRC"/[0-9]*.patch; do
  n=$(basename "$p")
  if git apply --3way "$p" >"$W/apply.log" 2>&1; then
    if [ -n "$(git diff --name-only --diff-filter=U)" ]; then :; fi
  fi
  conf=$(git diff --name-only --diff-filter=U)
  if [ -n "$conf" ]; then echo "CONFLICT in $n:"; echo "$conf" | sed 's/^/   /'; bad=1; git checkout -q -f HEAD; continue; fi
  git add -A; git commit -q -m "$n"; git diff HEAD~1 HEAD > "$W/out/$n"
done
[ $bad = 0 ] || { echo "refresh-patches: conflicts above; resolve by hand (git apply --3way) and commit to $DST"; exit 1; }
mkdir -p "$DST"; cp "$W/out"/*.patch "$DST/"; echo "refresh-patches: wrote $(ls "$DST" | wc -l) patches to ${DST#$ROOT/} for $NEW"
