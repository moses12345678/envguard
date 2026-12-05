#!/usr/bin/env python3
"""
Author: Moussa Diallo
Version: 2.0.0
License: MIT
Description: Securely generates and loads the AES-256 key used for AES-GCM.
             The key file must never be committed to version control.
"""
import os
import secrets

KEY_SIZE = 32  # AES-256


def save_key(key_file='data/aes.key'):
    """Generate a random AES-256 key and save it as hex (owner-readable only)."""
    os.makedirs(os.path.dirname(key_file) or ".", exist_ok=True)

    key = secrets.token_bytes(KEY_SIZE)

    # Create the file with 0600 permissions so other users can't read it
    fd = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        f.write(key.hex() + '\n')

    print(f"🔑 Key saved to {key_file}")


def load_key(key_file='data/aes.key'):
    """Load the AES key. Only the first line is read (old files also held an IV)."""
    with open(key_file, 'r') as f:
        key = bytes.fromhex(f.readline().strip())
    if len(key) != KEY_SIZE:
        raise ValueError(f"Invalid key in {key_file}: expected {KEY_SIZE} bytes")
    return key


if __name__ == "__main__":
    save_key()
