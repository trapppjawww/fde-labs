#!/usr/bin/env bash
# Copy one lab out as a standalone project, at a pinned version tag.
#   bash scripts/new-from-lab.sh lab-0 ~/code/my-lab-0          # latest tag for that lab
#   bash scripts/new-from-lab.sh lab-0 ~/code/my-lab-0 lab-0-v1 # exact tag
set -euo pipefail
lab="${1:?lab id, e.g. lab-0}"; dest="${2:?destination folder}"; tag="${3:-}"
if [ -z "$tag" ]; then
  tag="$(git tag --list "${lab}-v*" --sort=-v:refname | head -1)"
  [ -n "$tag" ] || { echo "No ${lab}-v* tag found; using HEAD"; tag=HEAD; }
fi
[ ! -e "$dest" ] || { echo "$dest already exists" >&2; exit 1; }
mkdir -p "$dest"
git archive "$tag" "labs/$lab" | tar -x -C "$dest" --strip-components=2
cd "$dest" && git init -q -b main && cp -n .env.example .env
echo "Created $dest from $tag. Next: cd $dest && python run.py && python check.py"
