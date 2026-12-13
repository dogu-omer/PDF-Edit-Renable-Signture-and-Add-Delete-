#!/usr/bin/env bash
set -euo pipefail
base="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
/usr/bin/python3 -c 'import tkinter, pypdf' || { echo 'Önce: sudo apt install python3-tk python3-pypdf'; exit 1; }
app="$HOME/.local/share/pdf-birlestirici"
menu="$HOME/.local/share/applications"
mkdir -p "$app" "$menu"
install -m 644 "$base/pdf_birlestirici.py" "$app/pdf_birlestirici.py"
cat > "$menu/pdf-birlestirici.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=PDF Birleştirici
Comment=PDF dosyalarını çevrimdışı birleştir
Exec=/usr/bin/python3 "$app/pdf_birlestirici.py"
Icon=application-pdf
Terminal=false
Categories=Office;Utility;
Keywords=PDF;Birleştir;Merge;
EOF
chmod 644 "$menu/pdf-birlestirici.desktop"
if command -v update-desktop-database >/dev/null; then update-desktop-database "$menu" || true; fi
printf '\nKurulum tamamlandı. Uygulamalar menüsünde PDF Birleştirici arayın.\n'
