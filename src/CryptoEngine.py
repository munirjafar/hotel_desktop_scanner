# ============================================================
# ENCRYPTION ENGINE
# ============================================================
import base64
import hashlib
import os

from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes


# Try to import crypto, fallback to simple encryption
try:
    from Cryptodome.Cipher import AES
    from Cryptodome.Random import get_random_bytes
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False
    print("⚠️ Install pycryptodome: pip install pycryptodome")



class CryptoEngine:
    def __init__(self):
        self.key_file = "hotel_master_key.key"
        self.master_key = self._load_or_create_key()

    def _load_or_create_key(self):
        if os.path.exists(self.key_file):
            with open(self.key_file, 'rb') as f:
                return f.read()
        else:
            if CRYPTO_AVAILABLE:
                key = get_random_bytes(32)
            else:
                key = hashlib.sha256(b"hotel_system_master_key_2024").digest()
            with open(self.key_file, 'wb') as f:
                f.write(key)
            return key

    def encrypt(self, data):
        if isinstance(data, str):
            data = data.encode('utf-8')
        if CRYPTO_AVAILABLE:
            nonce = get_random_bytes(12)
            cipher = AES.new(self.master_key, AES.MODE_GCM, nonce=nonce)
            ciphertext, tag = cipher.encrypt_and_digest(data)
            encrypted = nonce + tag + ciphertext
            return base64.b64encode(encrypted).decode('utf-8')
        else:
            key_bytes = self.master_key[:len(data)]
            encrypted = bytes([a ^ b for a, b in zip(data, key_bytes)])
            return base64.b64encode(encrypted).decode('utf-8')

    def decrypt(self, encrypted_base64):
        try:
            encrypted = base64.b64decode(encrypted_base64)
            if CRYPTO_AVAILABLE:
                nonce = encrypted[:12]
                tag = encrypted[12:28]
                ciphertext = encrypted[28:]
                cipher = AES.new(self.master_key, AES.MODE_GCM, nonce=nonce)
                decrypted = cipher.decrypt_and_verify(ciphertext, tag)
                return decrypted.decode('utf-8')
            else:
                key_bytes = self.master_key[:len(encrypted)]
                decrypted = bytes([a ^ b for a, b in zip(encrypted, key_bytes)])
                return decrypted.decode('utf-8')
        except Exception as e:
            raise Exception(f"Decryption failed: {e}")