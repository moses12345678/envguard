"""
Author: Moussa Diallo
License: MIT
Description: Encrypts the values of a .env file with AES-256-GCM.
             Each value gets its own random 12-byte nonce. Output format per line:
                 NAME = hex(nonce || ciphertext || tag)
"""

import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

NONCE_SIZE = 12


def encrypt_value(aesgcm, title, value):
    nonce = os.urandom(NONCE_SIZE)
    # The name is bound as associated data, so a value can't be moved under another name
    ciphertext = aesgcm.encrypt(nonce, value.encode(), title.encode())
    return (nonce + ciphertext).hex()


def read_env_file(input_file):
    """Return the (name, value) pairs of a .env file."""
    pairs = []
    with open(input_file, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export "):]
            if "=" not in line:
                raise ValueError(f"Invalid line in {input_file}: expected NAME=value")
            title, value = line.split("=", 1)
            pairs.append((title.strip(), value.strip()))
    return pairs


def encrypt_pairs(pairs, output_file, key):
    aesgcm = AESGCM(key)
    with open(output_file, "w") as f:
        for title, value in pairs:
            f.write(f"{title} = {encrypt_value(aesgcm, title, value)}\n")
    return len(pairs)


def encrypt_file(input_file, output_file, key):
    """Encrypt every NAME=value line of input_file. Returns the number of values encrypted."""
    return encrypt_pairs(read_env_file(input_file), output_file, key)
