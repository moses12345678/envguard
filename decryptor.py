#!/usr/bin/env python3
"""
Author: Moussa Diallo
Version: 2.0.0
License: MIT
Description: Decrypts AES-256-GCM values from .env_encrypted and writes them to .env_decrypted.
             Fails loudly if any value was tampered with or the wrong key is used.
"""

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from key_manager import load_key

NONCE_SIZE = 12


def decrypt_file(input_file, output_file, key):
    """
    Decrypts an encrypted file and writes the plaintext values to output_file.
    :param input_file: File containing lines of NAME = hex(nonce || ciphertext || tag).
    :param output_file: File where decrypted data will be saved.
    :param key: The AES-256 key.
    """
    aesgcm = AESGCM(key)
    lines_out = []

    with open(input_file, 'r') as f_in:
        for line in f_in:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            title, hex_blob = line.split("=", 1)
            title = title.strip()
            blob = bytes.fromhex(hex_blob.strip())
            nonce, ciphertext = blob[:NONCE_SIZE], blob[NONCE_SIZE:]

            try:
                data = aesgcm.decrypt(nonce, ciphertext, title.encode())
            except InvalidTag:
                raise ValueError(
                    f"Cannot decrypt '{title}': wrong key or the data was tampered with"
                ) from None

            lines_out.append(f"{title} = {data.decode()}\n")

    # Only write output once everything decrypted successfully
    with open(output_file, 'w') as f_out:
        f_out.writelines(lines_out)

    print(f"✅ Decrypted values written to {output_file}")


if __name__ == "__main__":
    key = load_key("data/aes.key")
    decrypt_file("data/.env_encrypted", "data/.env_decrypted", key)
