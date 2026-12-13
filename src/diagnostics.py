# SPDX-License-Identifier: GPL-3.0-only
"""Local diagnostics without PIN, token labels, document content or certificate identity."""
import importlib,platform,sys,shutil,subprocess

def main():
    print('PDF Studio 5.1.0 | Tanılama (PIN, belge ve sertifika kimliği toplanmaz)')
    print(platform.platform(),sys.version.split()[0],sys.executable)
    for name in ('tkinter','pymupdf','pypdf','PIL','reportlab','cryptography','asn1crypto','pkcs11','pyhanko'):
        try:
            mod=importlib.import_module(name);print(name,'OK',getattr(mod,'__version__',getattr(mod,'VersionBind','')))
        except Exception as e:print(name,'EKSİK/HATALI',type(e).__name__,str(e))
    for name in ('openssl','pdfsig','pcsc_scan'):
        print(name,shutil.which(name) or 'bulunamadı')
    try:
        from native_runtime import openssl_path
        exe=openssl_path(); print('OpenSSL yolu:',exe)
        subprocess.run([exe,'version'],check=False)
    except Exception as e: print('OpenSSL:',type(e).__name__,str(e))
    try:
        from card_engine import Settings,find_akis,card_preflight
        module=Settings().load().get('module') or find_akis()
        print('AKİS sürücü yolu:',module or 'bulunamadı')
        if module:
            try:print('Algılanan kart sayısı:',len(card_preflight(module)))
            except Exception as e:print('Kart kontrolü:',type(e).__name__,str(e))
    except Exception as e:print('Kart modülü:',type(e).__name__,str(e))
    print('Not: pyHanko yalnızca gelişmiş mod için gereklidir. PIN denenmedi.')
if __name__=='__main__':main()
