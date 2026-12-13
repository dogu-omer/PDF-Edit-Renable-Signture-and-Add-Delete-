#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
root="$(mktemp -d)"; trap 'rm -rf "$root"' EXIT
chmod 755 "$root"
install -d "$root/DEBIAN" "$root/usr/bin" "$root/usr/lib/pdf-birlestirici" "$root/usr/share/applications" "$root/usr/share/icons/hicolor/scalable/apps" "$root/usr/share/doc/pdf-birlestirici" "$root/usr/share/metainfo"
cat > "$root/DEBIAN/control" <<'CONTROL'
Package: pdf-birlestirici
Version: 5.1.0-3
Section: utils
Priority: optional
Architecture: all
Depends: python3 (>= 3.10), python3-tk, python3-pypdf (>= 5.4), python3-reportlab, python3-pil, python3-pil.imagetk, python3-pymupdf (>= 1.25.4), python3-cryptography, python3-pkcs11, python3-asn1crypto, openssl (>= 3.0), poppler-utils
Recommends: pcscd, libccid, pcsc-tools, python3-venv
Maintainer: Ömer DOĞU Bilişim Müh. Yazılım AI Danışmanlık Hizmetleri <211257472+dogu-omer@users.noreply.github.com>
Homepage: https://github.com/dogu-omer
Description: ÖMER DOĞU PDF & E-İmza Studio - PDF editing and signing
 Edit text and images by region. Merge, split, reorder and rotate PDF pages.
 Add visual signatures,
 create detached CAdES and experimental embedded PDF signatures with PKCS#12 or PKCS#11,
 create a local self-signed identity and check cryptographic integrity.
 Not a qualified electronic signature or full validation service.
CONTROL
install -m 644 src/*.py "$root/usr/lib/pdf-birlestirici/"
cat > "$root/usr/bin/pdf-birlestirici" <<'LAUNCH'
#!/bin/sh
venv="${XDG_DATA_HOME:-$HOME/.local/share}/od-pdf-studio/venv/bin/python"
if [ "${PDF_STUDIO_USE_VENV:-0}" = 1 ] && [ -x "$venv" ]; then exec "$venv" /usr/lib/pdf-birlestirici/pdf_studio.py "$@"; fi
if [ "${1:-}" = --diagnose ]; then exec /usr/bin/python3 /usr/lib/pdf-birlestirici/diagnostics.py; fi
exec /usr/bin/python3 /usr/lib/pdf-birlestirici/pdf_studio.py "$@"
LAUNCH
chmod 755 "$root/usr/bin/pdf-birlestirici"
ln -s pdf-birlestirici "$root/usr/bin/pdf-studio"
install -m 644 packaging/pdf-studio.desktop "$root/usr/share/applications/com.omerdogu.pdfstudio.desktop"
install -m 644 packaging/pdf-studio.svg "$root/usr/share/icons/hicolor/scalable/apps/com.omerdogu.pdfstudio.svg"
install -m 644 packaging/com.omerdogu.pdfstudio.metainfo.xml "$root/usr/share/metainfo/"
install -m 644 README.md SECURITY.md LICENSE THIRD-PARTY.md packaging/copyright "$root/usr/share/doc/pdf-birlestirici/"
mkdir -p dist
dpkg-deb --root-owner-group --build "$root" dist/pdf-birlestirici_5.1.0-3_all.deb
(cd dist; sha256sum pdf-birlestirici_5.1.0-3_all.deb > SHA256SUMS)
