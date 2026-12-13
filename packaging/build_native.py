# SPDX-License-Identifier: GPL-3.0-only
"""Build on the target OS. Native bundles are candidates, not signed releases."""
import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = 'OD-PDF-Studio'
VERSION = '5.1.0'


def run(*args):
    subprocess.run([str(x) for x in args], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-installer', action='store_true', help='Windows: portable ZIP only')
    args = parser.parse_args()
    if sys.platform not in ('win32', 'darwin'):
        raise SystemExit('Use packaging/build-deb.sh on Linux.')
    arch = platform.machine().lower()
    output = ROOT / 'native-dist'
    output.mkdir(exist_ok=True)
    cmd = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir', '--windowed', '--name', NAME, '--distpath', str(ROOT/'native-build'), '--workpath', str(ROOT/'build'), '--specpath', str(ROOT/'build'), '--paths', str(ROOT/'src'), '--collect-all', 'pymupdf', '--collect-all', 'pkcs11', '--collect-all', 'pyhanko', '--collect-all', 'pyhanko_certvalidator']
    for module in ('crypto_ui','card_ui','content_ui','native_runtime','diagnostics','card_cms'):
        cmd += ['--hidden-import',module]
    if sys.platform == 'win32':
        cmd += ['--version-file', str(ROOT/'packaging/windows-version.txt')]
    else:
        cmd += ['--osx-bundle-identifier','com.omerdogu.pdfstudio']
    run(*cmd, ROOT/'src/pdf_studio.py')
    if sys.platform == 'win32':
        bundle = ROOT/'native-build'/NAME
        run(bundle/(NAME+'.exe'),'--smoke-test')
        for file in ('LICENSE','README.md','SECURITY.md','THIRD-PARTY.md'):
            shutil.copy2(ROOT/file,bundle/file)
        shutil.make_archive(str(output/f'{NAME}-{VERSION}-windows-{arch}'), 'zip', root_dir=bundle.parent, base_dir=bundle.name)
        if not args.skip_installer:
            iscc = shutil.which('ISCC.exe') or str(Path(os.environ.get('ProgramFiles(x86)', 'C:/Program Files (x86)'))/'Inno Setup 6/ISCC.exe')
            if not Path(iscc).is_file():
                raise SystemExit('Inno Setup 6 gerekli. Portable ZIP hazır; --skip-installer ile yalnız ZIP üretebilirsiniz.')
            run(iscc, ROOT/'packaging/windows.iss')
    else:
        app = ROOT/'native-build'/(NAME+'.app')
        run(app/'Contents/MacOS'/NAME,'--smoke-test')
        run('codesign','--verify','--deep','--strict',app)
        stage = ROOT/'native-build/dmg-stage'
        if stage.exists(): shutil.rmtree(stage)
        stage.mkdir()
        run('ditto',app,stage/app.name)
        (stage/'Applications').symlink_to('/Applications')
        for file in ('LICENSE','README.md','SECURITY.md','THIRD-PARTY.md'):
            shutil.copy2(ROOT/file,stage/file)
        run('hdiutil','create','-ov','-volname',NAME,'-srcfolder',stage,'-format','UDZO',output/f'{NAME}-{VERSION}-macos-{arch}.dmg')
    import hashlib
    files = sorted(p for p in output.iterdir() if p.is_file() and p.name != 'SHA256SUMS')
    (output/'SHA256SUMS').write_text(''.join(f'{hashlib.file_digest(p.open("rb"), "sha256").hexdigest()}  {p.name}\n' for p in files), encoding='ascii')
    print('Native candidate artifacts:',output)

if __name__ == '__main__':
    main()
