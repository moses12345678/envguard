#!/usr/bin/env python3
"""
Author: Moussa Diallo
Version: 2.0.0
License: MIT
Description: Encrypts sensitive key-value pairs with AES-256-GCM and writes the result to .env_encrypted.
             Each value gets its own random 12-byte nonce. Output format per line:
                 NAME = hex(nonce || ciphertext || tag)
"""

import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from key_manager import load_key

NONCE_SIZE = 12


def encrypt_file(input_file, output_file, key):
    aesgcm = AESGCM(key)

    with open(input_file, 'r') as f_in, open(output_file, 'w') as f_out:
        for line in f_in:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            title, value = line.split("=", 1)
            title = title.strip()

            nonce = os.urandom(NONCE_SIZE)  # fresh nonce for every value
            # The variable name is bound as associated data, so an encrypted
            # value can't be moved under a different name without detection.
            ciphertext = aesgcm.encrypt(nonce, value.strip().encode(), title.encode())

            f_out.write(f"{title} = {(nonce + ciphertext).hex()}\n")

    print(f"✅ Encrypted values written to {output_file}")


if __name__ == "__main__":
    key = load_key("data/aes.key")
    encrypt_file("data/sensitive_output.txt", "data/.env_encrypted", key)
