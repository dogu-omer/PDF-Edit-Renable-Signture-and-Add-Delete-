# SPDX-License-Identifier: GPL-3.0-only
"""Platform-specific external middleware discovery; no download or PIN storage."""
import os
import shutil
import sys
from pathlib import Path


def openssl_candidates(platform, env):
    if platform == 'win32':
        base = Path(env.get('ProgramFiles', 'C:/Program Files'))
        return [base / 'OpenSSL/bin/openssl.exe', base / 'OpenSSL-Win64/bin/openssl.exe', base / 'Git/usr/bin/openssl.exe', Path('C:/Program Files/OpenSSL-Win64/bin/openssl.exe')]
    if platform == 'darwin':
        return [Path('/opt/homebrew/opt/openssl@3/bin/openssl'), Path('/usr/local/opt/openssl@3/bin/openssl'), Path('/opt/homebrew/bin/openssl'), Path('/usr/local/bin/openssl')]
    return [Path('/usr/bin/openssl'), Path('/usr/local/bin/openssl')]


def openssl_path(platform=None, env=None, which=None):
    platform = sys.platform if platform is None else platform
    env = os.environ if env is None else env
    which = shutil.which if which is None else which
    explicit = env.get('OD_OPENSSL_PATH')
    if explicit:
        p = Path(explicit).expanduser()
        if not p.is_absolute() or not p.is_file():
            raise FileNotFoundError('OD_OPENSSL_PATH geçerli bir OpenSSL dosyası olmalı.')
        return str(p.resolve())
    for p in openssl_candidates(platform, env):
        if p.is_file():
            return str(p.resolve())
    found = which('openssl')
    if found:
        return found
    raise FileNotFoundError('OpenSSL 3.x bulunamadı. Kurulum kılavuzunu inceleyin.')


def akis_candidates(platform=None, env=None):
    platform = sys.platform if platform is None else platform
    env = os.environ if env is None else env
    if platform == 'win32':
        w = Path(env.get('WINDIR', 'C:/Windows'))
        result = [w / 'System32/akisp11.dll']
        base = env.get('ProgramFiles')
        if base:
            result.extend(Path(base).glob('AKIS*/**/akisp11.dll'))
        return result
    if platform == 'darwin':
        return [Path('/usr/local/lib/libakisp11.dylib'), Path('/opt/homebrew/lib/libakisp11.dylib'), Path('/Library/Java/Extensions/libakisp11.dylib'), Path('/usr/lib/libakisp11.dylib'), *Path('/Library').glob('AKIS*/**/libakisp11.dylib'), *Path('/Applications').glob('AKIS*/**/libakisp11.dylib')]
    return [Path('/usr/lib/libakisp11.so'), Path('/usr/local/lib/libakisp11.so'), Path('/usr/lib64/libakisp11.so'), *Path('/usr/lib').glob('*/libakisp11.so'), *Path('/usr/lib').glob('*/akis*/libakisp11.so'), *Path('/opt').glob('akis*/**/libakisp11.so'), *Path('/opt').glob('AKIS*/**/libakisp11.so')]
