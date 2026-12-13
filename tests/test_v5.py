import unittest,tempfile,sys
from pathlib import Path
from datetime import datetime,timedelta,timezone
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa,ec,padding
from cryptography.x509.oid import NameOID
from pypdf import PdfWriter
import pymupdf as fitz
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from crypto_engine import _verify,verify_pades,sign_pdf_with_cms
from card_cms import detached_cms
from content_engine import pick_object
class NewTests(unittest.TestCase):
 def test_token_cms_and_pdf(self):
  for key in (rsa.generate_private_key(public_exponent=65537,key_size=2048),ec.generate_private_key(ec.SECP256R1())):
   with self.subTest(key=type(key).__name__),tempfile.TemporaryDirectory() as td:
    p=Path(td); now=datetime.now(timezone.utc); name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'SOFTWARE TEST ONLY')]); cert=x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(1).not_valid_before(now-timedelta(days=1)).not_valid_after(now+timedelta(days=1)).sign(key,hashes.SHA256()); der=cert.public_bytes(serialization.Encoding.DER)
    def raw_sign(data):return key.sign(data,padding.PKCS1v15(),hashes.SHA256()) if isinstance(key,rsa.RSAPrivateKey) else key.sign(data,ec.ECDSA(hashes.SHA256()))
    def cms(data):return detached_cms(data,der,raw_sign)
    self.assertTrue(_verify(cms(b'hello'),b'hello').integrity);self.assertFalse(_verify(cms(b'hello'),b'changed').integrity)
    src=p/'src.pdf';out=p/'signed.pdf';w=PdfWriter();w.add_blank_page(300,400);w.write(src);w.close();sign_pdf_with_cms(src,out,cms)
    self.assertTrue(verify_pades(out)[0].integrity); self.assertTrue(out.read_bytes().startswith(src.read_bytes()))
 def test_pick_text_and_image(self):
  with fitz.open() as doc:
   p=doc.new_page(width=400,height=400);p.insert_text((40,50),'ONE LINE');p.insert_text((40,100),'OTHER LINE');box=p.search_for('ONE LINE')[0];r=pick_object(p,box.tl+(2,2),'text');self.assertIn('ONE LINE',p.get_textbox(r));self.assertNotIn('OTHER LINE',p.get_textbox(r));self.assertIsNone(pick_object(p,(350,350),'text'))
   pix=fitz.Pixmap(fitz.csRGB,fitz.IRect(0,0,10,10),0);pix.clear_with(100);p.insert_image(fitz.Rect(100,150,200,250),pixmap=pix);self.assertEqual(pick_object(p,(150,200),'image'),fitz.Rect(100,150,200,250))
 def test_pkcs11_adapter_with_emulated_token(self):
  from types import SimpleNamespace
  from unittest.mock import patch
  from contextlib import nullcontext
  from card_engine import Settings,sign_card
  from crypto_engine import verify_cades
  key=rsa.generate_private_key(public_exponent=65537,key_size=2048);now=datetime.now(timezone.utc);name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'EMULATED TOKEN TEST')]);cert=x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(42).not_valid_before(now-timedelta(days=1)).not_valid_after(now+timedelta(days=1)).sign(key,hashes.SHA256());der=cert.public_bytes(serialization.Encoding.DER)
  attr=SimpleNamespace(CLASS='class',ID='id',VALUE='value');obj=SimpleNamespace(CERTIFICATE='certificate',PRIVATE_KEY='private');mech=SimpleNamespace(SHA256_RSA_PKCS='sha256',RSA_PKCS='rsa',ECDSA='ecdsa');fake=SimpleNamespace(Attribute=attr,ObjectClass=obj,Mechanism=mech)
  class Key:
   def sign(self,data,mechanism):
    assert mechanism==mech.SHA256_RSA_PKCS
    return key.sign(data,padding.PKCS1v15(),hashes.SHA256())
  class Session:
   def get_objects(self,query):
    assert query['id']==b'\x01'
    return [{'value':der}] if query['class']=='certificate' else [Key()]
  class Token:
   slot=SimpleNamespace(get_mechanisms=lambda:{mech.SHA256_RSA_PKCS})
   def open(self,user_pin):
    assert user_pin=='TEST ONLY';return nullcontext(Session())
  with tempfile.TemporaryDirectory() as td,patch.dict(sys.modules,{'pkcs11':fake}),patch('card_engine.card_preflight',return_value=['TEST']),patch('card_engine._token',return_value=Token()):
   d=Path(td);src=d/'source.pdf';mod=d/'driver.so';mod.touch();w=PdfWriter();w.add_blank_page(300,400);w.write(src);w.close();settings=Settings(d/'settings');sig=d/'out.p7s';pdf=d/'out.pdf';sign_card(src,sig,mod,'TEST','01','TEST ONLY',settings,False);self.assertTrue(verify_cades(sig,src).integrity);sign_card(src,pdf,mod,'TEST','01','TEST ONLY',settings,True);self.assertTrue(verify_pades(pdf)[0].integrity)
