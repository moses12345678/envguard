"""
Author: Moussa Diallo
License: MIT
Description: Decrypts AES-256-GCM values produced by the encryptor.
             Fails loudly if any value was tampered with or the wrong key is used.
"""

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .encryptor import NONCE_SIZE


def decrypt_value(aesgcm, title, hex_blob):
    blob = bytes.fromhex(hex_blob.strip())
    nonce, ciphertext = blob[:NONCE_SIZE], blob[NONCE_SIZE:]
    try:
        return aesgcm.decrypt(nonce, ciphertext, title.encode()).decode()
    except InvalidTag:
        raise ValueError(
            f"Cannot decrypt '{title}': wrong key or the data was tampered with"
        ) from None


def decrypt_lines(input_file, key):
    """Yield (name, value) for every encrypted line in input_file."""
    aesgcm = AESGCM(key)
    with open(input_file, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            title, hex_blob = line.split("=", 1)
            title = title.strip()
            yield title, decrypt_value(aesgcm, title, hex_blob)


def decrypt_file(input_file, output_file, key):
    """Decrypt input_file into a plain .env file. Nothing is written if any value fails."""
    values = list(decrypt_lines(input_file, key))
    with open(output_file, "w") as f_out:
        for title, value in values:
            f_out.write(f"{title}={value}\n")
    return len(values)
