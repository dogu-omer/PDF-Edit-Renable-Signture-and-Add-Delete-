#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
repo=https://github.com/dogu-omer/PDF-Edit-Renable-Signture-and-Add-Delete-.git
branch=release/5.1.0
command -v git >/dev/null
command -v gh >/dev/null
gh auth status
gh auth setup-git
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
# Source-only export: no credentials, customer documents, generated binaries or local settings.
git clone "$repo" "$work/repo"
cd "$work/repo"
if git ls-remote --exit-code --heads origin "$branch" >/dev/null 2>&1; then
  git switch --track "origin/$branch"
else
  git switch -c "$branch"
fi
# Existing historical source directories and releases are preserved.
for file in README.md LICENSE SECURITY.md THIRD-PARTY.md TEST-RESULTS.md requirements.txt requirements-card.txt; do
  install -m 644 "$root/$file" "$file"
done
for dir in src tests packaging scripts docs .github/workflows; do
  while IFS= read -r -d '' file; do
    rel="${file#"$root/"}"
    install -D -m "$(if [[ "$rel" == *.sh ]]; then echo 755; else echo 644; fi)" "$file" "$rel"
  done < <(find "$root/$dir" -type f \( -name '*.py' -o -name '*.md' -o -name '*.yml' -o -name '*.sh' -o -name '*.ps1' -o -name '*.iss' -o -name '*.txt' -o -name '*.xml' -o -name '*.desktop' -o -name '*.svg' -o -name copyright \) ! -path '*/__pycache__/*' -print0)
done
# Preserve existing repository ignore rules; add necessary exclusions only.
for pat in 'native-build/' 'native-dist/' 'build/' 'dist/' '.venv/' '__pycache__/' '*.p12' '*.pfx' '*.pem' '*.key' '*.cer' '*.crt' '*.der' '*.p7s' '*.p7m' '*.pdf' 'settings.json'; do
  grep -Fxq -- "$pat" .gitignore || printf '%s\n' "$pat" >> .gitignore
done
git add README.md LICENSE SECURITY.md THIRD-PARTY.md TEST-RESULTS.md requirements.txt requirements-card.txt .gitignore src tests packaging scripts docs .github/workflows
if git diff --cached --quiet; then echo 'Kaynaklar zaten güncel.'; else
  git diff --cached --stat
  git commit -m 'PDF Studio 5.1.0 multi-platform release candidate'
  git push -u origin "$branch"
fi
printf '\nKaynak dalı: %s/tree/%s\n' "${repo%.git}" "$branch"
printf 'CI sonuçları: %s/actions\n' "${repo%.git}"
