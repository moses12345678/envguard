"""
Default file locations, relative to the project root.

    .env.encrypted                 encrypted secrets       (commit)
    .envguard/aes.key              AES key                 (never commit)
    .envguard/aes.key.shared       AES key wrapped by RSA  (commit)
    .envguard/recipients/*.pem     teammates' public keys  (commit)
    ~/.envguard/keys/              your private RSA keys, outside any repo
"""

import os

ENCRYPTED_FILE = ".env.encrypted"
KEY_FILE = os.path.join(".envguard", "aes.key")
SHARED_FILE = os.path.join(".envguard", "aes.key.shared")
RECIPIENTS_DIR = os.path.join(".envguard", "recipients")
PRIVATE_KEYS_DIR = os.path.join(os.path.expanduser("~"), ".envguard", "keys")
