import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src.native_runtime import openssl_path, akis_candidates

class NativeTests(unittest.TestCase):
    def test_explicit_openssl(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'openssl.exe'; p.touch()
            self.assertEqual(openssl_path('win32', {'OD_OPENSSL_PATH':str(p)}, lambda _:None), str(p.resolve()))
    def test_invalid_override_fails(self):
        with self.assertRaises(FileNotFoundError):
            openssl_path('darwin', {'OD_OPENSSL_PATH':'/nonexistent/openssl'}, lambda _: '/bin/openssl')
    def test_windows_64bit_candidate(self):
        p=akis_candidates('win32',{'WINDIR':'C:/Windows','ProgramFiles':'C:/Program Files'})
        self.assertTrue(any(str(x).replace('\\','/').endswith('System32/akisp11.dll') for x in p))
        self.assertFalse(any('SysWOW64' in str(x) for x in p))
    def test_windows_current_openssl_directory(self):
        from src.native_runtime import openssl_candidates
        self.assertIn(Path('C:/Program Files') / 'OpenSSL/bin/openssl.exe', openssl_candidates('win32', {'ProgramFiles':'C:/Program Files'}))
    def test_apple_silicon_candidates(self):
        self.assertIn(Path('/opt/homebrew/opt/openssl@3/bin/openssl'), __import__('src.native_runtime',fromlist=['openssl_candidates']).openssl_candidates('darwin',{}))
    def test_fallback_to_path(self):
        self.assertEqual(openssl_path('linux',{},lambda _: '/usr/bin/openssl'),'/usr/bin/openssl')
