#!/usr/bin/env bash
# Check out every upstream source at the commit pinned in sources.lock.json.
# Usage: scripts/fetch_sources.sh <sources_dir>
set -euo pipefail
dir="${1:?sources dir}"; here="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$dir"
python3 - "$here/sources.lock.json" <<'PY' | while read -r id repo commit; do
import json, sys
for s in json.load(open(sys.argv[1], encoding="utf-8"))["sources"]: print(s["id"], s["repository"], s["commit"])
PY
  if [ ! -d "$dir/$id/.git" ]; then git init -q "$dir/$id"; git -C "$dir/$id" remote add origin "$repo"; fi
  git -C "$dir/$id" fetch -q --depth 1 origin "$commit"
  git -C "$dir/$id" -c advice.detachedHead=false checkout -q FETCH_HEAD
  echo "$id @ $commit"
done
