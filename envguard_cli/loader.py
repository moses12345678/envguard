"""
Author: Moussa Diallo
License: MIT
Description: Loads encrypted values into os.environ at app startup.
             Everything is decrypted in memory, nothing is written to disk.

Usage:
    import envguard_cli
    envguard_cli.load()
    SECRET_KEY = os.environ["SECRET_KEY"]

The key is read from the ENVGUARD_KEY environment variable (hex) if set,
otherwise from .envguard/aes.key.
"""

import os

from .decryptor import decrypt_lines
from .defaults import ENCRYPTED_FILE, KEY_FILE
from .key_manager import KEY_SIZE, load_key


def get_key(key_file=KEY_FILE):
    hex_key = os.environ.get("ENVGUARD_KEY")
    if hex_key:
        key = bytes.fromhex(hex_key.strip())
        if len(key) != KEY_SIZE:
            raise ValueError("ENVGUARD_KEY must be a 32-byte key in hex")
        return key

    if not os.path.exists(key_file):
        raise FileNotFoundError(
            f"No key found. Set ENVGUARD_KEY or run 'envguard-cli unlock' to create {key_file}"
        )
    return load_key(key_file)


def strip_quotes(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def read(path=ENCRYPTED_FILE, key_file=KEY_FILE):
    """Return the decrypted values as a dict, without touching os.environ."""
    key = get_key(key_file)
    return {name: strip_quotes(value) for name, value in decrypt_lines(path, key)}


def load(path=ENCRYPTED_FILE, key_file=KEY_FILE, override=False):
    """
    Decrypts every value in path and puts it in os.environ.
    Existing environment variables are kept unless override=True.
    Returns the names that were loaded.
    """
    # Decrypt everything first, so a bad line doesn't leave os.environ half loaded
    values = read(path, key_file)

    loaded = []
    for name, value in values.items():
        if override or name not in os.environ:
            os.environ[name] = value
            loaded.append(name)
    return loaded
