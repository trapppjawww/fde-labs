#!/usr/bin/env bash
# Install a plain git pre-commit hook that runs gitleaks on staged changes.
# Alternative to the pre-commit framework. Requires gitleaks on PATH:
#   https://github.com/gitleaks/gitleaks#installing  (v8.30.1 pinned in CI)
set -euo pipefail
root="$(git rev-parse --show-toplevel)"
hooks="$(git rev-parse --git-path hooks)"
mkdir -p "$hooks"
cfg="$root/.gitleaks.toml"
cat > "$hooks/pre-commit" <<HOOK
#!/usr/bin/env bash
# installed by scripts/install-hook.sh (gitleaks secret scan)
if ! command -v gitleaks >/dev/null 2>&1; then
  echo "pre-commit: gitleaks not found on PATH; secret scan SKIPPED." >&2
  exit 0
fi
exec gitleaks git --pre-commit --staged --redact --no-banner --config "$cfg"
HOOK
chmod +x "$hooks/pre-commit"
echo "Installed gitleaks pre-commit hook at $hooks/pre-commit"
