#!/usr/bin/env python3
"""CB6 device enrollment issuer. Receives credential ONLY via secret env.
Public release is ciphertext; never accepts an unapproved request."""
import base64, calendar, datetime, hashlib, json, os, pathlib, re, struct, sys
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
MAGIC=b"CB6P1051"
def parse_request(request, now):
    if set(request)!={"code","fingerprint","verified_period","verified_plan","owner_approved"}:
        raise ValueError("request schema")
    t=datetime.datetime.fromtimestamp(now,datetime.timezone.utc)
    month=t.year*100+t.month
    if request["verified_period"]!=month or request["verified_plan"]!="FREEMIUM" or request["owner_approved"] is not True:
        raise ValueError("Freemium approval absent")
    code=request["code"]
    if not isinstance(code,str) or not re.fullmatch(r"CB6E105\.[A-Za-z0-9_-]{100,1000}",code):
        raise ValueError("registration code")
    b=code.split(".",1)[1]
    raw=base64.urlsafe_b64decode(b+"="*((-len(b))%4))
    key=serialization.load_der_public_key(raw)
    if not isinstance(key,rsa.RSAPublicKey) or key.key_size!=3072 or key.public_numbers().e!=65537:
        raise ValueError("registration public key")
    canonical=key.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
    fp=hashlib.sha256(canonical).hexdigest()
    if raw!=canonical or fp!=request["fingerprint"]:raise ValueError("fingerprint mismatch")
    y=t.year+(t.month==12);m=t.month%12+1
    end=int(datetime.datetime(y,m,1,tzinfo=datetime.timezone.utc).timestamp())
    return key,fp,month,end
def issue(request,credential,now):
    key,fp,month,end=parse_request(request,now)
    if not isinstance(credential,bytes) or not re.fullmatch(rb"[A-Za-z0-9_-]{8,512}",credential):
        raise ValueError("credential unavailable")
    payload=struct.pack(">BIqqH",1,month,now,end,len(credential))+credential
    aes=AESGCM.generate_key(bit_length=256); iv=os.urandom(12)
    head=MAGIC+bytes.fromhex(fp)
    wrapped=key.encrypt(aes,padding.OAEP(mgf=padding.MGF1(hashes.SHA1()),algorithm=hashes.SHA256(),label=None))
    assert len(wrapped)==384
    return head+struct.pack(">H",len(wrapped))+wrapped+iv+AESGCM(aes).encrypt(iv,payload,head),fp,month
def main():
    try:
        p=pathlib.Path(sys.argv[1])
        if p.stat().st_size>4096:raise ValueError("request limit")
        request=json.loads(p.read_text())
        credential=os.environ.get("TOMTOM_API_KEY","").encode("ascii")
        now=int(datetime.datetime.now(datetime.timezone.utc).timestamp())
        envelope,fp,period=issue(request,credential,now)
        out=pathlib.Path(sys.argv[2]);out.write_bytes(envelope);out.chmod(0o600)
        # Only public device fingerprint, period, ciphertext hash; no secret.
        print(json.dumps({"fingerprint":fp,"period":period,"ciphertext_sha256":hashlib.sha256(envelope).hexdigest(),"key_publication":False}))
    except Exception:
        sys.exit("ISSUANCE_REJECTED")
if __name__=="__main__":main()
