#!/usr/bin/env bash
# Runs once when the devcontainer / Codespace is created. Installs only free,
# pinned tools. Never installs or asks for an API key.
set -euo pipefail
GITLEAKS_VERSION=8.30.1
arch="$(uname -m)"; case "$arch" in x86_64) a=x64;; aarch64|arm64) a=arm64;; *) a="$arch";; esac
if ! command -v gitleaks >/dev/null 2>&1; then
  curl -sSfL "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_linux_${a}.tar.gz" \
    | sudo tar -xz -C /usr/local/bin gitleaks
fi
pip install --quiet --user "pre-commit==4.7.0"
if [ -f .pre-commit-config.yaml ] && git rev-parse --git-dir >/dev/null 2>&1; then
  ~/.local/bin/pre-commit install || true
fi
# Create a key-free .env (recorded mode) next to every .env.example.
for ex in .env.example labs/*/.env.example; do
  [ -f "$ex" ] || continue
  d="$(dirname "$ex")"
  [ -f "$d/.env" ] || { cp "$ex" "$d/.env"; echo "Created $d/.env from .env.example (recorded mode, no key)."; }
done
echo "Ready. Try: python run.py   (inside a lab folder; recorded mode, no key)"
