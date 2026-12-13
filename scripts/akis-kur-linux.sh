#!/usr/bin/env bash
set -euo pipefail
[[ $EUID != 0 ]] || { echo 'Normal kullanıcıyla çalıştırın.'; exit 1; }
base="${XDG_DATA_HOME:-$HOME/.local/share}/od-pdf-studio"
sudo apt install python3-venv python3-pkcs11 python3-asn1crypto pcscd libccid pcsc-tools -y
/usr/bin/python3 -m venv --system-site-packages "$base/venv"
"$base/venv/bin/python" -m pip install 'pyHanko[pkcs11]==0.37.0'
"$base/venv/bin/python" -c 'import pkcs11, pyhanko, fitz; print("Kart motoru bağımlılıkları kuruldu")'
echo 'AKİS sürücüsünü Kamu SM üzerinden ayrıca kurun. Gelişmiş mod için PDF_STUDIO_USE_VENV=1 pdf-studio komutunu kullanın. Temel imza için yalnızca pdf-studio yeterlidir.'
