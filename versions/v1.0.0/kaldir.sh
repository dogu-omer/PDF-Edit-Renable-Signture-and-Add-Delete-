#!/usr/bin/env bash
set -euo pipefail
rm -f -- "$HOME/.local/share/pdf-birlestirici/pdf_birlestirici.py" "$HOME/.local/share/applications/pdf-birlestirici.desktop"
rmdir -- "$HOME/.local/share/pdf-birlestirici" 2>/dev/null || true
if command -v update-desktop-database >/dev/null; then update-desktop-database "$HOME/.local/share/applications" || true; fi
printf 'Uygulama kaldırıldı. PDF belgeleriniz değiştirilmedi.\n'
