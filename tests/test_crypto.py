# SPDX-License-Identifier: GPL-3.0-only
import tempfile, unittest, os
from pathlib import Path
from datetime import datetime, timedelta, timezone
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID
from pypdf import PdfWriter, PdfReader
from src.crypto_engine import sign_cades, sign_pades, verify_cades, verify_pades, create_local_identity

class CryptoTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.d=Path(self.tmp.name); self.source=self.d/'belge.pdf'; self.p12=self.d/'test.p12'; self.ca=self.d/'test.pem'
        w=PdfWriter(); w.add_blank_page(300,400); w.write(self.source); w.close()
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'PDF Studio TEST ONLY')]); now=datetime.now(timezone.utc)
        cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(days=1)).not_valid_after(now+timedelta(days=1)).add_extension(x509.BasicConstraints(ca=True,path_length=None),critical=True).sign(key,hashes.SHA256()))
        self.p12.write_bytes(pkcs12.serialize_key_and_certificates(b'test',key,cert,None,serialization.BestAvailableEncryption(b'password')))
        self.ca.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    def test_cades_detached_and_tamper(self):
        out=self.d/'belge.p7s'; sign_cades(self.source,self.p12,'password',out)
        self.assertTrue(verify_cades(out,self.source).integrity)
        self.assertTrue(verify_cades(out,self.source,self.ca).trusted)
        self.source.write_bytes(b'changed'); self.assertFalse(verify_cades(out,self.source).integrity)
    def test_pades_integrity_and_source_preserved(self):
        before=self.source.read_bytes(); out=self.d/'signed.pdf'; sign_pades(self.source,self.p12,'password',out)
        self.assertEqual(self.source.read_bytes(),before)
        self.assertEqual(len(PdfReader(out).pages),1)
        self.assertTrue(verify_pades(out)[0].integrity)
        self.assertTrue(verify_pades(out,self.ca)[0].trusted)
        self.assertTrue(out.read_bytes().startswith(before))
    def test_pades_tamper(self):
        out=self.d/'signed.pdf'; sign_pades(self.source,self.p12,'password',out)
        before=out.read_bytes(); after=before.replace(b'300 400 ]',b'301 400 ]',1)
        self.assertNotEqual(before,after); out.write_bytes(after)
        self.assertFalse(verify_pades(out)[0].integrity)
    def test_refuse_append(self):
        out=self.d/'signed.pdf'; sign_pades(self.source,self.p12,'password',out)
        with out.open('ab') as f: f.write(b'\n% new revision\n')
        self.assertFalse(verify_pades(out)[0].integrity)
    def test_wrong_password_preserves_destination(self):
        out=self.d/'signed.pdf'; out.write_bytes(b'old')
        with self.assertRaises(Exception): sign_pades(self.source,self.p12,'wrong',out)
        self.assertEqual(out.read_bytes(),b'old')
    def test_protect_inputs(self):
        with self.assertRaises(ValueError): sign_cades(self.source,self.p12,'password',self.source)
        with self.assertRaises(ValueError): sign_cades(self.source,self.p12,'password',self.p12)
    def test_reject_second_pades(self):
        out=self.d/'signed.pdf'; sign_pades(self.source,self.p12,'password',out)
        with self.assertRaises(ValueError): sign_pades(out,self.p12,'password',self.d/'second.pdf')
    def test_untrusted_without_root(self):
        out=self.d/'belge.p7s'; sign_cades(self.source,self.p12,'password',out)
        result=verify_cades(out,self.source); self.assertTrue(result.integrity); self.assertIsNone(result.trusted)

    def test_local_identity_unique_and_private(self):
        p12=self.d/'company.p12'; pem=self.d/'company.pem'
        fp=create_local_identity(p12,pem,'a long password','Ömer DOĞU')
        cert=x509.load_pem_x509_certificate(pem.read_bytes())
        self.assertEqual(fp,cert.fingerprint(hashes.SHA256()).hex().upper())
        self.assertIn('Ömer DOĞU',cert.subject.rfc4514_string())
        if os.name != "nt":
            self.assertEqual(p12.stat().st_mode & 0o777,0o600)
        with self.assertRaises(ValueError):
            pkcs12.load_key_and_certificates(p12.read_bytes(), b"incorrect")
        with self.assertRaises(FileExistsError): create_local_identity(p12,pem,'a long password','Ömer DOĞU')
        signed=self.d/'signed.pdf'; sign_pades(self.source,p12,'a long password',signed)
        self.assertEqual(verify_pades(signed,pem)[0].fingerprint,fp)
        self.assertTrue(verify_pades(signed,pem)[0].trusted)
    def test_unrelated_root_not_trusted(self):
        p12=self.d/'other.p12'; pem=self.d/'other.pem'
        create_local_identity(p12,pem,'a long password','other')
        sig=self.d/'file.p7s'; sign_cades(self.source,self.p12,'password',sig)
        self.assertFalse(verify_cades(sig,self.source,pem).trusted)
    def test_pades_reject_unsigned(self):
        self.assertEqual(verify_pades(self.source),[])
