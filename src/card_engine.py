# SPDX-License-Identifier: GPL-3.0-only
"""PKCS#11 adapter for user-installed vendor middleware. No PIN persistence.
Hardware signing via optional pyHanko; no qualified-signature or EYP claim.
"""
import json,os,platform,sys,tempfile,uuid,asyncio
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from crypto_engine import _protect,_atomic,_verify,sign_pdf_with_cms
from hashlib import sha256
from cryptography.hazmat.primitives.asymmetric import rsa,ec,utils

class Settings:
    KEYS={'module','token','cert_id','tsa','imzager'}
    def __init__(self,base=None):
        if base is None:
            base=Path(os.environ.get('APPDATA',Path.home()/'AppData/Roaming')) if sys.platform=='win32' else Path.home()/'Library/Application Support' if sys.platform=='darwin' else Path(os.environ.get('XDG_CONFIG_HOME',Path.home()/'.config'))
            base=base/'od-pdf-studio'
        self.base=Path(base);self.path=self.base/'settings.json'; self.roots=self.base/'roots'; self.intermediates=self.base/'intermediates'
    def load(self):
        try:return {k:v for k,v in json.loads(self.path.read_text(encoding='utf-8')).items() if k in self.KEYS and isinstance(v,str)}
        except (OSError,ValueError,AttributeError):return {}
    def save(self,data):
        self.base.mkdir(parents=True,exist_ok=True,mode=0o700);_atomic(self.path,json.dumps({k:v for k,v in data.items() if k in self.KEYS and isinstance(v,str)},ensure_ascii=False,indent=2).encode())
    def bundle(self):
        roots=list(sorted(self.roots.glob('*.pem')))
        if not roots:raise ValueError('Önceden doğrulanmış en az bir kök sertifika yükleyin.')
        dst=self.base/'trust-roots.pem';_atomic(dst,b'\n'.join(p.read_bytes() for p in roots));return dst

def find_akis(candidates=None):
    if candidates is None:
        from native_runtime import akis_candidates
        candidates = akis_candidates()
    return next((str(Path(p).resolve()) for p in candidates if Path(p).is_file()),'')

def read_cert(path):
    raw=Path(path).read_bytes()
    try:return x509.load_pem_x509_certificate(raw)
    except ValueError:return x509.load_der_x509_certificate(raw)

def import_root(settings,path,root):
    cert=read_cert(path)
    if not cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca:raise ValueError('CA sertifikası değil.')
    if root:
        if cert.subject!=cert.issuer:raise ValueError('Kök yerine ara sertifika olarak yükleyin.')
        cert.verify_directly_issued_by(cert)
    fp=cert.fingerprint(hashes.SHA256()).hex().upper();folder=settings.roots if root else settings.intermediates;folder.mkdir(parents=True,exist_ok=True,mode=0o700);out=folder/(fp+'.pem');_atomic(out,cert.public_bytes(serialization.Encoding.PEM));return out,fp

def _token(module, label=None):
    if not module or not Path(module).is_file():raise ValueError('Önce güvenilir AKİS/PKCS#11 sürücüsünü seçin.')
    try:import pkcs11
    except ImportError as e:raise RuntimeError('python-pkcs11 gerekli. Akıllı kart kurulum kılavuzunu izleyin.') from e
    if not Path(module).is_file():raise ValueError('Önce güvenilir AKİS/PKCS#11 sürücüsünü seçin.')
    lib=pkcs11.lib(str(Path(module).resolve()));tokens=list(lib.get_tokens())
    if label is None:return tokens
    matched=[t for t in tokens if t.label.strip()==label]
    if len(matched)!=1:raise ValueError('Kart etiketi yok veya birden fazla eşleşme var.')
    return matched[0]

def list_tokens(module):return [t.label.strip() for t in _token(module)]

def list_certs(module,token,pin):
    tok=_token(module,token)
    import pkcs11
    with tok.open(user_pin=pin) as session:
        result=[]
        for obj in session.get_objects({pkcs11.Attribute.CLASS:pkcs11.ObjectClass.CERTIFICATE}):
            cert=x509.load_der_x509_certificate(bytes(obj[pkcs11.Attribute.VALUE]));id=bytes(obj[pkcs11.Attribute.ID]);
            if id:result.append((id.hex(),cert.subject.rfc4514_string(),cert.fingerprint(hashes.SHA256()).hex().upper()))
        return result

def card_preflight(module,advanced=False):
    if not module or not Path(module).is_file():raise ValueError('AKİS sürücüsü bulunamadı; .so / .dll / .dylib dosyasını seçin.')
    try:import pkcs11
    except ImportError as e:raise RuntimeError('PKCS#11 Python modülü eksik. Ubuntu: sudo apt install python3-pkcs11 python3-asn1crypto') from e
    if advanced:
        try:import pyhanko.sign
        except ImportError as e:raise RuntimeError('Zaman damgası / görünür kriptografik imza için ek pyHanko ortamı gerekir. Temel imza için TSA alanını boş bırakın ve görünür imzayı kapatın.') from e
    # Load driver / list tokens without requesting PIN.
    tokens=list_tokens(module)
    if not tokens:raise ValueError('Kart algılanmadı. Kart okuyucuyu, AKİS sürücüsünü ve pcscd hizmetini kontrol edin.')
    return tokens

def sign_card(source,destination,module,token,cert_id,pin,settings,pdf=True,tsa='',visible=False):
    """Basic card signing uses distro PKCS#11 and ASN.1 libraries (no pip)."""
    card_preflight(module,bool(tsa or visible))
    if tsa or visible:return _sign_card_optional(source,destination,module,token,cert_id,pin,settings,pdf,tsa,visible)
    import pkcs11
    from card_cms import detached_cms
    out=_protect(destination,source,module)
    id=bytes.fromhex(cert_id)
    if not id:raise ValueError('Sertifika seçilmedi.')
    tok=_token(module,token)
    with tok.open(user_pin=pin) as session:
        certs=list(session.get_objects({pkcs11.Attribute.CLASS:pkcs11.ObjectClass.CERTIFICATE,pkcs11.Attribute.ID:id}))
        keys=list(session.get_objects({pkcs11.Attribute.CLASS:pkcs11.ObjectClass.PRIVATE_KEY,pkcs11.Attribute.ID:id}))
        if len(certs)!=1 or len(keys)!=1:raise ValueError('Seçilen sertifikanın eşleşen tek özel anahtarı bulunamadı. Kart ve sertifikayı yeniden seçin.')
        der=bytes(certs[0][pkcs11.Attribute.VALUE]);cert=x509.load_der_x509_certificate(der); public=cert.public_key()
        from datetime import datetime,timezone
        now=datetime.now(timezone.utc)
        if not cert.not_valid_before_utc<=now<=cert.not_valid_after_utc:raise ValueError('Sertifika geçerlilik tarihi dışında.')
        try:
            usage=cert.extensions.get_extension_for_class(x509.KeyUsage).value
            if not (usage.digital_signature or usage.content_commitment):raise ValueError('Sertifika imzalama yetkisi içermiyor.')
        except x509.ExtensionNotFound:pass
        key=keys[0]; mechanisms=tok.slot.get_mechanisms()
        if isinstance(public,rsa.RSAPublicKey):
            if pkcs11.Mechanism.SHA256_RSA_PKCS in mechanisms:
                def sign(data):return bytes(key.sign(data,mechanism=pkcs11.Mechanism.SHA256_RSA_PKCS))
            elif pkcs11.Mechanism.RSA_PKCS in mechanisms:
                def sign(data):return bytes(key.sign(bytes.fromhex('3031300d060960864801650304020105000420')+sha256(data).digest(),mechanism=pkcs11.Mechanism.RSA_PKCS))
            else:raise ValueError('Kart RSA SHA-256 PKCS#1 imzalama mekanizması sunmuyor.')
        elif isinstance(public,ec.EllipticCurvePublicKey):
            if pkcs11.Mechanism.ECDSA not in mechanisms:raise ValueError('Kart ECDSA mekanizması sunmuyor.')
            def sign(data):
                raw=bytes(key.sign(sha256(data).digest(),mechanism=pkcs11.Mechanism.ECDSA));n=(public.key_size+7)//8
                if len(raw)!=2*n:raise ValueError('Kartın ECDSA imza biçimi desteklenmiyor.')
                return utils.encode_dss_signature(int.from_bytes(raw[:n],'big'),int.from_bytes(raw[n:],'big'))
        else:raise ValueError('Desteklenmeyen kart anahtar türü.')
        chain=[read_cert(p).public_bytes(serialization.Encoding.DER) for p in settings.intermediates.glob('*.pem')]
        def builder(data):return detached_cms(data,der,sign,chain)
        if pdf:return sign_pdf_with_cms(source,out,builder)
        data=Path(source).read_bytes();signature=builder(data)
        if not _verify(signature,data).integrity:raise ValueError('Kart imzası doğrulanamadı; çıktı yazılmadı.')
        _atomic(out,signature);return out

def _sign_card_optional(source,destination,module,token,cert_id,pin,settings,pdf=True,tsa='',visible=True):
    try:
        from pyhanko.sign import signers,fields
        from pyhanko.sign.pkcs11 import PKCS11Signer
        from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
        from pyhanko.sign.timestamps import HTTPTimeStamper
        from pyhanko.keys import load_certs_from_pemder
        import asyncio
    except ImportError as e:raise RuntimeError('pyHanko[pkcs11] imza motoru gerekli. Kurulum kılavuzuna bakın.') from e
    if tsa and not tsa.startswith('https://'):raise ValueError('Zaman damgası için HTTPS adresi girin.')
    out=_protect(destination,source,module);id=bytes.fromhex(cert_id)
    if not id:raise ValueError('Sertifika seçilmedi.')
    # Keep key operations in token, never read private key material.
    chain=list(load_certs_from_pemder([str(p) for p in settings.intermediates.glob('*.pem')]))
    timestamp=HTTPTimeStamper(tsa) if tsa else None
    with _token(module,token).open(user_pin=pin) as session:
        signer=PKCS11Signer(session,cert_id=id,key_id=id,ca_chain=chain)
        if pdf:
            import io
            with open(source,'rb') as f:
                w=IncrementalPdfFileWriter(f);name='ODSignature-'+uuid.uuid4().hex
                spec=fields.SigFieldSpec(sig_field_name=name,on_page=0,box=(0,0,0,0))
                if visible:
                    # Place a visible signature field only after explicit user choice; no legal-status text.
                    from pypdf import PdfReader
                    reader=PdfReader(source);box=reader.pages[0].mediabox
                    x,y=float(box.left),float(box.bottom);width,height=float(box.width),float(box.height)
                    if width>=240 and height>=100:spec=fields.SigFieldSpec(sig_field_name=name,on_page=0,box=(int(x+12),int(y+12),int(x+min(width-12,240)),int(y+75)))
                meta=signers.PdfSignatureMetadata(field_name=name,md_algorithm='sha256',subfilter=fields.SigSeedSubFilter.PADES)
                buf=io.BytesIO();signers.PdfSigner(meta,signer=signer,timestamper=timestamp,new_field_spec=spec).sign_pdf(w,output=buf);data=buf.getvalue()
        else:
            with open(source,'rb') as f:data=signer.sign_general_data(f,'sha256',detached=True,use_cades=True,timestamper=timestamp).dump()
    _atomic(out,data);return out

def validate_pdf(path,settings,online=False):
    if not online:
        from crypto_engine import verify_pades
        ca=settings.bundle() if list(settings.roots.glob('*.pem')) else None
        return [f'Bütünlük: {"DOĞRULANDI" if r.integrity else "BAŞARISIZ"}\nGüven zinciri: {"DOĞRULANDI" if r.trusted is True else "DOĞRULANMADI" if r.trusted is False else "KONTROL EDİLMEDİ"}\nSertifika: {r.subject}\nSHA-256: {r.fingerprint}\n{r.detail}' for r in verify_pades(path,ca)]
    try:import pyhanko.sign
    except ImportError as e:raise RuntimeError('Çevrimiçi doğrulama için gelişmiş pyHanko ortamı gerekli. Çevrimdışı kontrolü seçebilirsiniz.') from e
    from pyhanko.pdf_utils.reader import PdfFileReader
    from pyhanko.sign.validation import validate_pdf_signature
    from pyhanko.keys import load_certs_from_pemder
    from pyhanko_certvalidator import ValidationContext
    roots=list(load_certs_from_pemder([str(settings.bundle())])); chain=list(load_certs_from_pemder([str(p) for p in settings.intermediates.glob('*.pem')]))
    # Online hard-fail revocation. Offline mode cannot assert full trust.
    vc=ValidationContext(trust_roots=roots,other_certs=chain,allow_fetching=online,revocation_mode='hard-fail' if online else 'soft-fail')
    with open(path,'rb') as f:
        reader=PdfFileReader(f);return [validate_pdf_signature(s,signer_validation_context=vc).pretty_print_details() for s in reader.embedded_signatures]
