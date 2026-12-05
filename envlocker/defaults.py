"""
Default file locations, relative to the project root.

    .env.encrypted                 encrypted secrets       (commit)
    .envlocker/aes.key              AES key                 (never commit)
    .envlocker/aes.key.shared       AES key wrapped by RSA  (commit)
    .envlocker/recipients/*.pem     teammates' public keys  (commit)
    ~/.envlocker/keys/              your private RSA keys, outside any repo
"""

import os

ENCRYPTED_FILE = ".env.encrypted"
KEY_FILE = os.path.join(".envlocker", "aes.key")
SHARED_FILE = os.path.join(".envlocker", "aes.key.shared")
RECIPIENTS_DIR = os.path.join(".envlocker", "recipients")
PRIVATE_KEYS_DIR = os.path.join(os.path.expanduser("~"), ".envlocker", "keys")
