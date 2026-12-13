# SPDX-License-Identifier: GPL-3.0-only
import tempfile, unittest, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from card_engine import Settings, import_root, find_akis
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from datetime import datetime,timezone,timedelta
class SettingsTests(unittest.TestCase):
 def test_save_no_secrets(self):
  with tempfile.TemporaryDirectory() as d:
   s=Settings(Path(d));s.save({'module':'/path/akis.so','pin':'secret','token':'t'}); self.assertEqual(s.load(),{'module':'/path/akis.so','token':'t'});self.assertNotIn('secret',s.path.read_text())
 def test_discovery(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'libakisp11.so';p.touch();self.assertEqual(find_akis([p]),str(p.resolve()));self.assertTrue(Path(find_akis([p])).samefile(p));self.assertEqual(find_akis([p.with_name('missing.so')]),'')
 def test_import_root(self):
  with tempfile.TemporaryDirectory() as d:
   key=rsa.generate_private_key(public_exponent=65537,key_size=2048); name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Test root')]);now=datetime.now(timezone.utc); c=x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(1).not_valid_before(now-timedelta(days=1)).not_valid_after(now+timedelta(days=1)).add_extension(x509.BasicConstraints(ca=True,path_length=None),critical=True).sign(key,hashes.SHA256()); p=Path(d)/'root.cer';p.write_bytes(c.public_bytes(serialization.Encoding.DER));s=Settings(Path(d)/'settings'); dest,fp=import_root(s,p,True);self.assertTrue(dest.exists());self.assertEqual(fp,c.fingerprint(hashes.SHA256()).hex().upper());self.assertTrue(s.bundle().exists())
