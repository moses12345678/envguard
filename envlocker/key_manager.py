"""
Author: Moussa Diallo
License: MIT
Description: Generates and loads the AES-256 key used for AES-GCM.
             The key file must never be committed to version control.
"""

import os
import secrets

from .defaults import KEY_FILE

KEY_SIZE = 32  # AES-256


def write_private_file(path, data):
    """Write a file only the owner can read (0600)."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)


def save_key(key_file=KEY_FILE, key=None, force=False):
    """Save key (or a new random one). Refuses to replace an existing key unless force=True."""
    if os.path.exists(key_file) and not force:
        raise FileExistsError(f"{key_file} already exists. Replacing it would make your secrets unreadable.")
    key = key or secrets.token_bytes(KEY_SIZE)
    write_private_file(key_file, (key.hex() + "\n").encode())
    return key


def load_key(key_file=KEY_FILE):
    with open(key_file, "r") as f:
        key = bytes.fromhex(f.readline().strip())
    if len(key) != KEY_SIZE:
        raise ValueError(f"Invalid key in {key_file}: expected {KEY_SIZE} bytes")
    return key
