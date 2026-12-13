#!/usr/bin/env bash
# Sign only the release checksum manifest with your own GPG key.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../dist"
[[ $# == 1 && $1 =~ ^[A-Fa-f0-9]{40,64}$ ]] || { echo 'Kullanım: bash scripts/sign-release.sh TAM_GPG_PARMAK_IZI'; exit 1; }
fp="$1"
sha256sum -c SHA256SUMS
gpg --list-secret-keys "$fp" >/dev/null
[[ ! -e SHA256SUMS.asc && ! -e publisher-public.asc ]] || { echo 'İmzalı yayın zaten var. Önce yeni sürüm oluşturun.'; exit 1; }
gpg --armor --local-user "$fp" --detach-sign --output SHA256SUMS.asc SHA256SUMS
gpg --armor --export "$fp" > publisher-public.asc
gpg --verify SHA256SUMS.asc SHA256SUMS
printf 'Yayın parmak izi: %s\nYalnızca SHA256SUMS.asc ve publisher-public.asc paylaşın; özel anahtar paylaşılmaz.\n' "$fp"
