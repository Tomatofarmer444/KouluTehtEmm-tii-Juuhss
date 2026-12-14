import base64, hashlib, hmac, os

def _stream(key, nonce, n):
    out = b""
    counter = 0
    while len(out) < n:
        out += hashlib.sha256(key + nonce + counter.to_bytes(8, "big")).digest()
        counter += 1
    return out[:n]

def new_key():
    return base64.urlsafe_b64encode(os.urandom(32))

def encrypt(data, key):
    nonce = os.urandom(16)
    ct = bytes(a ^ b for a, b in zip(data, _stream(key, nonce, len(data))))
    mac = hmac.new(key, nonce + ct, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + ct + mac)

def decrypt(token, key):
    raw = base64.urlsafe_b64decode(token)
    nonce, ct, mac = raw[:16], raw[16:-32], raw[-32:]
    if not hmac.compare_digest(mac, hmac.new(key, nonce + ct, hashlib.sha256).digest()):
        raise ValueError("Väärä avain tai tiedostoa on muokattu")
    return bytes(a ^ b for a, b in zip(ct, _stream(key, nonce, len(ct))))