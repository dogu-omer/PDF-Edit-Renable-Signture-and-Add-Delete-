# SPDX-License-Identifier: GPL-3.0-only
"""Local CMS/CAdES-BES and experimental PDF detached CMS signing.
No qualified-signature, timestamp or revocation validation claim.
"""
from dataclasses import dataclass
from pathlib import Path
from io import BytesIO
from datetime import datetime, timezone, timedelta
import os, re, secrets, shutil, subprocess, tempfile
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, ec
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (DictionaryObject, NameObject, NumberObject, ArrayObject,
                            ByteStringObject, TextStringObject)

PUBLISHER = 'Ömer DOĞU Bilişim Müh. Yazılım AI Danışmanlık Hizmetleri'

@dataclass(frozen=True)
class Verification:
    integrity: bool
    trusted: bool | None = None
    subject: str = ''
    fingerprint: str = ''
    detail: str = ''


def _openssl(args, *, password=None):
    try:
        from .native_runtime import openssl_path
    except ImportError:
        from native_runtime import openssl_path
    exe = openssl_path()
    version = subprocess.run([exe, 'version'], capture_output=True, timeout=15)
    if version.returncode or not version.stdout.startswith(b'OpenSSL 3.'):
        raise RuntimeError('OpenSSL 3.x gerekli; OD_OPENSSL_PATH ile güvenilir OpenSSL 3 dosyasını seçin.')
    return subprocess.run([exe, *map(str,args)], input=password, capture_output=True, timeout=120)


def _require(result):
    if result.returncode:
        raise ValueError(result.stderr.decode('utf-8','replace').strip() or 'OpenSSL işlemi başarısız.')
    return result


def _protect(destination, *sources):
    out = Path(destination).absolute()
    for s in map(Path,sources):
        if out.resolve() == s.resolve() or (out.exists() and s.exists() and os.path.samefile(out,s)):
            raise ValueError('Çıktı kaynak belge veya sertifika ile aynı olamaz.')
    return out


def _atomic(out, data):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=out.parent, prefix='.pdf-studio-', delete=False) as f:
            temp = Path(f.name); f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(temp,out)
    finally:
        if temp: temp.unlink(missing_ok=True)


def _identity(path, password):
    key,cert,chain = pkcs12.load_key_and_certificates(Path(path).read_bytes(), password.encode('utf-8'))
    if key is None or cert is None: raise ValueError('PKCS#12 içinde özel anahtar ve sertifika bulunmalı.')
    if not isinstance(key,(rsa.RSAPrivateKey,ec.EllipticCurvePrivateKey)):
        raise ValueError('Yalnızca RSA ve EC anahtarlar desteklenir.')
    if isinstance(key,rsa.RSAPrivateKey) and key.key_size < 2048: raise ValueError('RSA anahtarı en az 2048 bit olmalı.')
    return key,cert,chain or []


def _cms(data, identity, password, *, pdf=False):
    key,cert,chain = _identity(identity,password)
    # Use the same issuerSerial-compatible CMS builder as the AKİS adapter.
    # No temporary private-key file; avoids the OpenSSL 3.5-only signing flag.
    try:
        from .card_cms import detached_cms
    except ImportError:
        from card_cms import detached_cms
    from cryptography.hazmat.primitives.asymmetric import padding
    if isinstance(key, rsa.RSAPrivateKey):
        def sign(message): return key.sign(message, padding.PKCS1v15(), hashes.SHA256())
    else:
        def sign(message): return key.sign(message, ec.ECDSA(hashes.SHA256()))
    return detached_cms(data, cert.public_bytes(serialization.Encoding.DER), sign,
                        [c.public_bytes(serialization.Encoding.DER) for c in chain])


def sign_cades(source, identity, password, destination):
    out=_protect(destination,source,identity)
    data=Path(source).read_bytes()
    der=_cms(data,identity,password)
    if not _verify(der,data).integrity: raise ValueError('Üretilen imza doğrulanamadı.')
    _atomic(out,der)
    return out


def _verify(der,data,ca=None):
    with tempfile.TemporaryDirectory(prefix='od-verify-') as td:
        d=Path(td); (d/'sig').write_bytes(der); (d/'input').write_bytes(data)
        args=['cms','-verify','-binary','-inform','DER','-in',d/'sig','-content',d/'input','-out',d/'verified','-signer',d/'signer.pem']
        # -noverify skips only chain validation; cryptographic integrity is still checked.
        result=_openssl(args+['-noverify'])
        if result.returncode: return Verification(False,None,detail='İmza veya belge bütünlüğü doğrulanamadı.')
        if (d/'verified').read_bytes()!=data: return Verification(False,None,detail='Doğrulanan içerik uyuşmuyor.')
        subject=fp=''
        try:
            cert=x509.load_pem_x509_certificate((d/'signer.pem').read_bytes())
            subject=cert.subject.rfc4514_string(); fp=cert.fingerprint(hashes.SHA256()).hex().upper()
        except (OSError,ValueError): pass
        trusted=None
        if ca:
            # Explicitly selected trust anchor only; no automatic OS trust.
            result=_openssl(args+['-CAfile',Path(ca).resolve(),'-no-CApath','-no-CAstore','-purpose','any','-cades'])
            trusted=result.returncode==0
        return Verification(True,trusted,subject,fp,'Bütünlük kontrolü; zaman damgası ve iptal durumu kontrol edilmedi.')


def verify_cades(signature, source, ca=None):
    return _verify(Path(signature).read_bytes(),Path(source).read_bytes(),ca)


def _signature_fields(reader):
    return [(k,v) for k,v in (reader.get_fields() or {}).items() if v.get('/FT')=='/Sig']


def sign_pades(source, identity, password, destination):
    """Create a PDF incremental revision with ETSI.CAdES.detached CMS.
    Interoperability/profile certification is not implied. Refuses existing signatures.
    """
    out=_protect(destination,source,identity)
    return sign_pdf_with_cms(source,out,lambda data: _cms(data,identity,password,pdf=True))

def sign_pdf_with_cms(source,destination,cms_builder):
    """Experimental single-signature incremental PDF writer; callback never receives a private key."""
    out=_protect(destination,source)
    original=Path(source).read_bytes(); reader=PdfReader(BytesIO(original),strict=True)
    if reader.is_encrypted or not reader.pages: raise ValueError('Şifreli veya boş PDF desteklenmiyor.')
    if _signature_fields(reader): raise ValueError('Mevcut imza alanı var; bu sürüm çoklu imzayı desteklemiyor.')
    if reader.trailer['/Root'].get('/Perms'): raise ValueError('PDF imzalama/izin kısıtlaması içeriyor.')
    writer=PdfWriter(BytesIO(original),incremental=True)
    try:
        # Fixed width numeric placeholders keep xref offsets stable when patched.
        marker=[int('8'+str(secrets.randbelow(10**9)).zfill(9)) for _ in range(3)]
        if len(set(marker))!=3: raise ValueError('İmza alanı oluşturulamadı; tekrar deneyin.')
        reserved=32768
        now=datetime.now(timezone.utc).strftime("D:%Y%m%d%H%M%S+00'00'")
        sig=DictionaryObject({NameObject('/Type'):NameObject('/Sig'),NameObject('/Filter'):NameObject('/Adobe.PPKLite'),NameObject('/SubFilter'):NameObject('/ETSI.CAdES.detached'),NameObject('/ByteRange'):ArrayObject([NumberObject(0),*[NumberObject(n) for n in marker]]),NameObject('/Contents'):ByteStringObject(b'\0'*reserved),NameObject('/M'):TextStringObject(now)})
        sigref=writer._add_object(sig)
        page=writer.pages[0]
        field=DictionaryObject({NameObject('/Type'):NameObject('/Annot'),NameObject('/Subtype'):NameObject('/Widget'),NameObject('/FT'):NameObject('/Sig'),NameObject('/T'):TextStringObject('ODSignature-'+secrets.token_hex(8)),NameObject('/F'):NumberObject(132),NameObject('/Rect'):ArrayObject([NumberObject(0)]*4),NameObject('/V'):sigref,NameObject('/P'):page.indirect_reference})
        ref=writer._add_object(field)
        if '/Annots' not in page: page[NameObject('/Annots')]=ArrayObject()
        page['/Annots'].append(ref)
        root=writer._root_object
        # A catalog version override avoids modifying the original PDF header.
        if str(root.get('/Version','/1.7')) != '/2.0' and not original.startswith(b'%PDF-2.0'):
            root[NameObject('/Version')]=NameObject('/1.7')
            if '/Extensions' not in root: root[NameObject('/Extensions')]=DictionaryObject()
            extensions=root['/Extensions']
            if '/ESIC' not in extensions: extensions[NameObject('/ESIC')]=DictionaryObject({NameObject('/BaseVersion'):NameObject('/1.7'),NameObject('/ExtensionLevel'):NumberObject(2)})
        if '/AcroForm' not in root:
            root[NameObject('/AcroForm')]=writer._add_object(DictionaryObject({NameObject('/Fields'):ArrayObject(),NameObject('/SigFlags'):NumberObject(3)}))
        form=root['/AcroForm']
        if '/XFA' in form: raise ValueError('XFA formları desteklenmiyor.')
        if '/Fields' not in form: form[NameObject('/Fields')]=ArrayObject()
        form['/Fields'].append(ref); form[NameObject('/SigFlags')]=NumberObject(3)
        buf=BytesIO(); writer.write(buf); raw=buf.getvalue()
    finally: writer.close()
    if not raw.startswith(original): raise ValueError('PDF artımlı yazım doğrulanamadı.')
    placeholder=b'<' + b'0'*(reserved*2) + b'>'
    start=raw.find(placeholder,len(original)); end=start+len(placeholder)
    if start<0 or raw.count(placeholder)!=1: raise ValueError('İmza alanı eşsiz değil.')
    # Match only actual ByteRange, not accidental content.
    pattern=rb'(/ByteRange\s*\[\s*0\s+)'+rb'\s+'.join(str(n).encode() for n in marker)+rb'(\s*\])'
    m=list(re.finditer(pattern,raw[len(original):]))
    if len(m)!=1: raise ValueError('ByteRange ayrıştırılamadı.')
    m=m[0]; begin=len(original)+m.start()+len(m.group(1)); finish=len(original)+m.end()-len(m.group(2))
    segment=raw[begin:finish]; values=[start,end,len(raw)-end]
    if any(v>=10**10 for v in values): raise ValueError('PDF çok büyük.')
    replacement=re.sub(rb'\d{10}',lambda match: str(values.pop(0)).encode().rjust(10,b' '),segment)
    raw=raw[:begin]+replacement+raw[finish:]
    der=cms_builder(raw[:start]+raw[end:])
    if len(der)>reserved: raise ValueError('İmza ayrılan alana sığmadı.')
    raw=raw[:start]+b'<'+der.hex().encode().ljust(reserved*2,b'0')+b'>'+raw[end:]
    result=_verify_pdf_bytes(raw)
    if len(result)!=1 or not result[0].integrity: raise ValueError('Üretilen PDF imzası doğrulanamadı.')
    _atomic(out,raw); return out


def _der_unpad(raw):
    if len(raw)<2 or raw[0]!=0x30: raise ValueError('CMS DER biçimi geçersiz.')
    n=raw[1]; header=2
    if n&128:
        size=n&127
        if size==0 or size>4 or len(raw)<2+size: raise ValueError('CMS DER uzunluğu geçersiz.')
        n=int.from_bytes(raw[2:2+size],'big'); header+=size
    end=header+n
    if end>len(raw) or any(raw[end:]): raise ValueError('CMS dolgu alanı geçersiz.')
    return raw[:end]


def _verify_pdf_bytes(raw,ca=None):
    try:
        reader=PdfReader(BytesIO(raw),strict=True)
        fields=_signature_fields(reader); results=[]
        for _,field in fields:
            try:
                sig=field['/V'].get_object()
                if sig.get('/SubFilter') not in ('/ETSI.CAdES.detached','/adbe.pkcs7.detached'): raise ValueError('Desteklenmeyen imza alt tipi.')
                br=[int(x) for x in sig['/ByteRange']]
                if len(br)!=4 or br[0]!=0 or not 0<br[1]<br[2]<=len(raw) or br[2]+br[3]!=len(raw) or br[3]<0:
                    raise ValueError('İmza güncel dosyanın tamamını kapsamıyor (veya sonradan revizyon var).')
                gap=raw[br[1]:br[2]]
                if not re.fullmatch(rb'<[0-9a-fA-F\s]+>',gap): raise ValueError('İmza boşluğu yalnızca hex CMS içermeli.')
                content=bytes.fromhex(gap[1:-1].decode('ascii'))
                parsed=sig['/Contents']; parsed=parsed.original_bytes if hasattr(parsed,'original_bytes') else bytes(parsed)
                if content!=parsed: raise ValueError('İmza alanı eşleşmiyor.')
                results.append(_verify(_der_unpad(content),raw[:br[1]]+raw[br[2]:],ca))
            except Exception as exc: results.append(Verification(False,None,detail=str(exc)))
        return results
    except Exception as exc: return [Verification(False,None,detail=str(exc))]


def verify_pades(path,ca=None):
    return _verify_pdf_bytes(Path(path).read_bytes(),ca)


def create_local_identity(destination, public_certificate, password, name, organization=PUBLISHER):
    """Local self-signed identity. NOT a qualified certificate or trusted corporate seal."""
    out=_protect(destination,public_certificate); public=Path(public_certificate).absolute()
    if out.exists() or public.exists(): raise FileExistsError('Mevcut sertifika dosyası üzerine yazılmaz.')
    if len(password)<12: raise ValueError('En az 12 karakterlik parola belirleyin.')
    if not name.strip() or not organization.strip(): raise ValueError('Ad ve kurum gerekli.')
    key=rsa.generate_private_key(public_exponent=65537,key_size=3072)
    name_obj=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,name),x509.NameAttribute(NameOID.ORGANIZATION_NAME,organization)])
    now=datetime.now(timezone.utc)
    cert=(x509.CertificateBuilder().subject_name(name_obj).issuer_name(name_obj).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=5)).not_valid_after(now+timedelta(days=365)).add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True).add_extension(x509.KeyUsage(digital_signature=True,content_commitment=True,key_encipherment=False,data_encipherment=False,key_agreement=False,key_cert_sign=False,crl_sign=False,encipher_only=None,decipher_only=None),critical=True).sign(key,hashes.SHA256()))
    encoded=pkcs12.serialize_key_and_certificates(b'OD local identity',key,cert,None,serialization.BestAvailableEncryption(password.encode('utf-8')))
    # exclusive creation protects prior private keys
    fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        with os.fdopen(fd,'wb') as f: f.write(encoded)
        with public.open('xb') as f: f.write(cert.public_bytes(serialization.Encoding.PEM))
    except Exception:
        out.unlink(missing_ok=True); raise
    return cert.fingerprint(hashes.SHA256()).hex().upper()
