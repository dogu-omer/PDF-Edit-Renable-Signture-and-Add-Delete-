# SPDX-License-Identifier: GPL-3.0-only
"""Minimal detached CAdES signing certificate v2 profile, using external signer.
No timestamp, revocation or legal qualification claim. RSA PKCS#1 v1.5 / ECDSA SHA-256.
"""
from hashlib import sha256
from asn1crypto import cms, tsp, x509 as ax509
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import rsa, ec

def detached_cms(data, certificate_der, sign, chain=()):
    cert=ax509.Certificate.load(certificate_der)
    public=x509.load_der_x509_certificate(certificate_der).public_key()
    if isinstance(public,rsa.RSAPublicKey) and public.key_size>=2048: algorithm='sha256_rsa'
    elif isinstance(public,ec.EllipticCurvePublicKey) and public.key_size>=256: algorithm='sha256_ecdsa'
    else: raise ValueError('Desteklenmeyen veya yetersiz imza anahtarı (RSA ≥2048 / EC ≥256).')
    # Imzager expects the issuerSerial hint even when SignerInfo.sid already
    # identifies the certificate. Use the issuing CA DN, not the subject DN
    # or the subject's serialNumber (which may be a personal identifier).
    ess=tsp.SigningCertificateV2({'certs':[{
        'cert_hash':sha256(certificate_der).digest(),
        'issuer_serial':{
            'issuer':[ax509.GeneralName(name='directory_name', value=cert.issuer)],
            'serial_number':cert.serial_number,
        },
    }]})
    attrs=cms.CMSAttributes([
        {'type':'content_type','values':['data']},
        {'type':'message_digest','values':[sha256(data).digest()]},
        {'type':'signing_certificate_v2','values':[ess]},
    ])
    # CMS signs the DER SET OF tag (0x31), not the context-specific tag in SignerInfo.
    signature=sign(attrs.dump())
    info=cms.SignerInfo({'version':'v1','sid':{'issuer_and_serial_number':{'issuer':cert.issuer,'serial_number':cert.serial_number}},'digest_algorithm':{'algorithm':'sha256'},'signed_attrs':attrs,'signature_algorithm':{'algorithm':algorithm},'signature':signature})
    certs=[cert]+[ax509.Certificate.load(b) for b in dict.fromkeys(chain) if b!=certificate_der]
    return cms.ContentInfo({'content_type':'signed_data','content':cms.SignedData({'version':'v1','digest_algorithms':[{'algorithm':'sha256'}],'encap_content_info':{'content_type':'data'},'certificates':certs,'signer_infos':[info]})}).dump()
