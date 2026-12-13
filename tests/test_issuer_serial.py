"""Regression: Imzager 2.10.7 expects issuerSerial in ESSCertIDv2."""
import unittest, tempfile, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from hashlib import sha256
from asn1crypto import cms, tsp, x509 as ax509
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, ec, padding
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID
from pypdf import PdfReader, PdfWriter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from card_cms import detached_cms
from crypto_engine import sign_pdf_with_cms, verify_pades, _verify, sign_cades, sign_pades

class IssuerSerialRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        now=datetime.now(timezone.utc)
        ca_key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        issuer=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Test issuing CA')])
        cls.ca=x509.CertificateBuilder().subject_name(issuer).issuer_name(issuer).public_key(ca_key.public_key()).serial_number(5).not_valid_before(now-timedelta(days=1)).not_valid_after(now+timedelta(days=1)).add_extension(x509.BasicConstraints(ca=True,path_length=None),critical=True).sign(ca_key,hashes.SHA256())
        cls.identities=[]
        for key in (rsa.generate_private_key(public_exponent=65537,key_size=2048),ec.generate_private_key(ec.SECP256R1())):
            cert=x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Test signer')])).issuer_name(issuer).public_key(key.public_key()).serial_number(0x123456789abcdef).not_valid_before(now-timedelta(days=1)).not_valid_after(now+timedelta(days=1)).sign(ca_key,hashes.SHA256())
            cls.identities.append((key,cert))
    def assert_issuer(self, blob, cert):
        sd=cms.ContentInfo.load(blob)['content']; si=sd['signer_infos'][0]
        a=[a for a in si['signed_attrs'] if a['type'].dotted=='1.2.840.113549.1.9.16.2.47']
        self.assertEqual(len(a),1)
        self.assertEqual(len(a[0]['values']),1)
        ess=a[0]['values'][0]['certs'][0]; der=cert.public_bytes(serialization.Encoding.DER); ac=ax509.Certificate.load(der)
        self.assertEqual(ess['cert_hash'].native,sha256(der).digest())
        self.assertIsNotNone(ess['issuer_serial'].native,'ESSCertIDv2.issuerSerial missing')
        serial=ess['issuer_serial']; self.assertEqual(serial['serial_number'].native,ac.serial_number)
        self.assertEqual(len(serial['issuer']),1)
        self.assertEqual(serial['issuer'][0].name,'directory_name')
        self.assertEqual(serial['issuer'][0].chosen.untag().dump(),ac.issuer.dump())
        self.assertNotEqual(serial['issuer'][0].chosen.untag().dump(),ac.subject.dump())
    def test_card_cades_rsa_ecdsa(self):
        for key,cert in self.identities:
            with self.subTest(key=type(key).__name__):
                der=cert.public_bytes(serialization.Encoding.DER)
                def sign(data): return key.sign(data,padding.PKCS1v15(),hashes.SHA256()) if isinstance(key,rsa.RSAPrivateKey) else key.sign(data,ec.ECDSA(hashes.SHA256()))
                blob=detached_cms(b'test',der,sign,[self.ca.public_bytes(serialization.Encoding.DER)])
                self.assert_issuer(blob,cert); self.assertTrue(_verify(blob,b'test').integrity); self.assertFalse(_verify(blob,b'tampered').integrity)
    def test_card_pades_rsa_ecdsa(self):
        for key,cert in self.identities:
            with self.subTest(key=type(key).__name__),tempfile.TemporaryDirectory() as td:
                d=Path(td); src=d/'source.pdf'; out=d/'signed.pdf'; w=PdfWriter();w.add_blank_page(300,400);w.write(src);w.close()
                der=cert.public_bytes(serialization.Encoding.DER)
                def sign(data): return key.sign(data,padding.PKCS1v15(),hashes.SHA256()) if isinstance(key,rsa.RSAPrivateKey) else key.sign(data,ec.ECDSA(hashes.SHA256()))
                sign_pdf_with_cms(src,out,lambda data:detached_cms(data,der,sign))
                field=next(f for f in PdfReader(out).get_fields().values() if f.get('/FT')=='/Sig')
                self.assert_issuer(bytes(field['/V']['/Contents']),cert); self.assertTrue(verify_pades(out)[0].integrity)
    def test_pkcs12_cades_and_pades(self):
        key,cert=self.identities[0]
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);src=d/'source.pdf'; p12=d/'key.p12';sig=d/'out.p7s';pdf=d/'out.pdf'; w=PdfWriter(); w.add_blank_page(300,400);w.write(src);w.close()
            p12.write_bytes(pkcs12.serialize_key_and_certificates(b'test',key,cert,[self.ca],serialization.BestAvailableEncryption(b'password')))
            sign_cades(src,p12,'password',sig);self.assert_issuer(sig.read_bytes(),cert)
            sign_pades(src,p12,'password',pdf); field=next(f for f in PdfReader(pdf).get_fields().values() if f.get('/FT')=='/Sig');self.assert_issuer(bytes(field['/V']['/Contents']),cert)
