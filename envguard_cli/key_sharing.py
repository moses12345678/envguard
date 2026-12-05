"""
Author: Moussa Diallo
License: MIT
Description: Share the AES key securely with teammates using RSA (hybrid encryption).

    1. Each person runs `envguard-cli keygen NAME` once:
         ~/.envguard/keys/NAME_private.pem   stays on their machine
         .envguard/recipients/NAME.pem       public key, commit it
    2. Whoever holds the AES key runs `envguard-cli share`: the key is encrypted with
       every public key in .envguard/recipients/ (RSA-OAEP + SHA-256).
    3. A teammate runs `envguard-cli unlock NAME` to recover the AES key.

    Adding someone: add their public key and run `share` again.
    Removing someone: delete their public key, `envguard-cli rotate`, then `share` again.
"""

import hashlib
import json
import os

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from .defaults import PRIVATE_KEYS_DIR, RECIPIENTS_DIR, SHARED_FILE
from .key_manager import KEY_SIZE, write_private_file

RSA_KEY_SIZE = 3072
SHARED_FORMAT_VERSION = 1

OAEP = padding.OAEP(
    mgf=padding.MGF1(algorithm=hashes.SHA256()),
    algorithm=hashes.SHA256(),
    label=None,
)


def fingerprint(public_key):
    """SHA-256 of the DER-encoded public key, used to find a recipient's entry."""
    der = public_key.public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return hashlib.sha256(der).hexdigest()


def private_key_path(name, keys_dir=PRIVATE_KEYS_DIR):
    return os.path.join(keys_dir, f"{name}_private.pem")


def generate_keypair(name, passphrase=None, keys_dir=PRIVATE_KEYS_DIR, recipients_dir=RECIPIENTS_DIR):
    """Create an RSA key pair. Returns (private_path, public_path, fingerprint)."""
    private_path = private_key_path(name, keys_dir)
    public_path = os.path.join(recipients_dir, f"{name}.pem")
    if os.path.exists(private_path):
        raise FileExistsError(f"{private_path} already exists; refusing to overwrite it")

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=RSA_KEY_SIZE)

    encryption = (
        serialization.BestAvailableEncryption(passphrase.encode())
        if passphrase else serialization.NoEncryption()
    )
    write_private_file(private_path, private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        encryption,
    ))

    os.makedirs(recipients_dir, exist_ok=True)
    with open(public_path, "wb") as f:
        f.write(private_key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        ))

    return private_path, public_path, fingerprint(private_key.public_key())


def load_recipients(recipients_dir=RECIPIENTS_DIR):
    """Load every *.pem public key in recipients_dir as {name: public_key}."""
    if not os.path.isdir(recipients_dir):
        raise FileNotFoundError(f"{recipients_dir}/ not found. Run 'envguard-cli keygen NAME' first")

    recipients = {}
    for filename in sorted(os.listdir(recipients_dir)):
        if not filename.endswith(".pem"):
            continue
        with open(os.path.join(recipients_dir, filename), "rb") as f:
            key = serialization.load_pem_public_key(f.read())
        if not isinstance(key, rsa.RSAPublicKey):
            raise ValueError(f"{filename} is not an RSA public key")
        if key.key_size < RSA_KEY_SIZE:
            raise ValueError(f"{filename} is only {key.key_size} bits; need at least {RSA_KEY_SIZE}")
        recipients[filename[:-len(".pem")]] = key

    if not recipients:
        raise ValueError(f"No public keys found in {recipients_dir}/")
    return recipients


def share_key(aes_key, recipients_dir=RECIPIENTS_DIR, output_file=SHARED_FILE):
    """Encrypt the AES key for every recipient. Returns the recipient names."""
    recipients = load_recipients(recipients_dir)
    entries = {}
    for name, public_key in recipients.items():
        entries[fingerprint(public_key)] = {
            "name": name,
            "wrapped_key": public_key.encrypt(aes_key, OAEP).hex(),
        }

    os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
    with open(output_file, "w") as f:
        json.dump({
            "version": SHARED_FORMAT_VERSION,
            "algorithm": "RSA-OAEP-SHA256",
            "recipients": entries,
        }, f, indent=2)

    return list(recipients)


def unlock_key(private_key_file, shared_file=SHARED_FILE, passphrase=None):
    """Recover the AES key from the shared file using your private key."""
    with open(private_key_file, "rb") as f:
        private_key = serialization.load_pem_private_key(
            f.read(), password=passphrase.encode() if passphrase else None
        )

    with open(shared_file, "r") as f:
        shared = json.load(f)
    if shared.get("version") != SHARED_FORMAT_VERSION:
        raise ValueError(f"Unsupported shared key format: {shared.get('version')}")

    entry = shared["recipients"].get(fingerprint(private_key.public_key()))
    if entry is None:
        raise PermissionError("The AES key was not shared with this private key")

    aes_key = private_key.decrypt(bytes.fromhex(entry["wrapped_key"]), OAEP)
    if len(aes_key) != KEY_SIZE:
        raise ValueError("Recovered key has the wrong length")
    return aes_key
