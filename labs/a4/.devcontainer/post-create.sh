#!/usr/bin/env bash
# Runs once when the devcontainer / Codespace is created (and again on every rebuild).
# Installs only free, pinned, checksum-verified tools. Never installs or asks for an API key.
set -euo pipefail
GITLEAKS_VERSION=8.30.1
PRE_COMMIT_VERSION=4.7.0
declare -A GITLEAKS_SHA256=(
  [x64]=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
  [arm64]=e4a487ee7ccd7d3a7f7ec08657610aa3606637dab924210b3aee62570fb4b080
)
arch="$(uname -m)"; case "$arch" in x86_64) a=x64;; aarch64|arm64) a=arm64;; *) a="$arch";; esac
if ! command -v gitleaks >/dev/null 2>&1; then
  tgz="$(mktemp)"
  curl -sSfL -o "$tgz" "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_linux_${a}.tar.gz"
  echo "${GITLEAKS_SHA256[$a]:-missing}  $tgz" | sha256sum -c --quiet - || { echo "gitleaks checksum mismatch; not installing" >&2; exit 1; }
  sudo tar -xzf "$tgz" -C /usr/local/bin gitleaks
  rm -f "$tgz"
fi
pip install --quiet --user "pre-commit==${PRE_COMMIT_VERSION}"
if [ -f .pre-commit-config.yaml ] && git rev-parse --git-dir >/dev/null 2>&1; then
  ~/.local/bin/pre-commit install || true
fi
# Create a key-free .env (recorded mode) next to every .env.example.
for ex in .env.example labs/*/.env.example; do
  [ -f "$ex" ] || continue
  d="$(dirname "$ex")"
  [ -f "$d/.env" ] || { cp "$ex" "$d/.env"; echo "Created $d/.env from .env.example (recorded mode, no key)."; }
done
# Marker for the L.5 check: proves this container ran its own setup.
date -u +%Y-%m-%dT%H:%M:%SZ > "$HOME/.fde-post-create"
echo "Ready. Try: python run.py   (inside a lab folder; recorded mode, no key)"
