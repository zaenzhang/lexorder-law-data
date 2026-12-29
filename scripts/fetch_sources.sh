#!/usr/bin/env bash
# Check out every upstream source at the commit pinned in sources.lock.json. A source with "paths" is
# fetched and checked out for those folders only; Git LFS files are never downloaded.
# Usage: scripts/fetch_sources.sh <sources_dir>
set -euo pipefail
export GIT_LFS_SKIP_SMUDGE=1
dir="${1:?sources dir}"; here="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$dir"
python3 - "$here/sources.lock.json" <<'PY' | while read -r id repo commit paths; do
import json, sys
for s in json.load(open(sys.argv[1], encoding="utf-8"))["sources"]: print(s["id"], s["repository"], s["commit"], *s.get("paths", []))
PY
  if [ ! -d "$dir/$id/.git" ]; then git init -q "$dir/$id"; git -C "$dir/$id" remote add origin "$repo"; fi
  filter=()
  if [ -n "$paths" ]; then
    # shellcheck disable=SC2086  # folder names without blanks
    git -C "$dir/$id" sparse-checkout set $paths; filter=(--filter=blob:none)
  fi
  git -C "$dir/$id" fetch -q --depth 1 "${filter[@]}" origin "$commit"
  git -C "$dir/$id" -c advice.detachedHead=false checkout -q FETCH_HEAD
  echo "$id @ $commit"
done
