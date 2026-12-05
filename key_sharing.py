#!/usr/bin/env python3
"""
Author: Moussa Diallo
Version: 1.0.0
License: MIT
Description: Share the AES key securely with teammates using RSA (hybrid encryption).

    1. Each person runs `keygen NAME` once:
         keys/NAME_private.pem   -> stays on their machine (never commit)
         recipients/NAME.pem     -> public key, commit it to the repo
    2. Whoever holds data/aes.key runs `share`: the AES key is encrypted with
       every public key in recipients/ (RSA-OAEP + SHA-256) into data/aes.key.shared.
    3. A teammate runs `unlock --private keys/NAME_private.pem` to recover
       data/aes.key, then decrypts .env_encrypted as usual.

    Adding someone: add their public key and re-run `share`.
    Removing someone: delete their public key, generate a NEW AES key,
    re-encrypt the secrets and re-run `share` (they may have kept the old key).
"""

import argparse
import getpass
import hashlib
import json
import os

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from key_manager import load_key

RSA_KEY_SIZE = 3072
MIN_RSA_KEY_SIZE = 3072
SHARED_FORMAT_VERSION = 1

OAEP = padding.OAEP(
    mgf=padding.MGF1(algorithm=hashes.SHA256()),
    algorithm=hashes.SHA256(),
    label=None,
)


def _write_private(path, data):
    """Write a file readable only by the owner (0600)."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(data)


def fingerprint(public_key):
    """SHA-256 of the DER-encoded public key: identifies a recipient's entry."""
    der = public_key.public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return hashlib.sha256(der).hexdigest()


def generate_keypair(name, keys_dir='keys', recipients_dir='recipients', passphrase=None):
    """Create an RSA key pair. The private key is encrypted with the passphrase if one is given."""
    os.makedirs(keys_dir, exist_ok=True)
    os.makedirs(recipients_dir, exist_ok=True)

    private_path = os.path.join(keys_dir, f"{name}_private.pem")
    public_path = os.path.join(recipients_dir, f"{name}.pem")
    if os.path.exists(private_path):
        raise FileExistsError(f"{private_path} already exists; refusing to overwrite it")

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=RSA_KEY_SIZE)

    encryption = (
        serialization.BestAvailableEncryption(passphrase.encode())
        if passphrase else serialization.NoEncryption()
    )
    _write_private(private_path, private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        encryption,
    ))

    with open(public_path, 'wb') as f:
        f.write(private_key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        ))

    print(f"🔐 Private key: {private_path} (keep it secret, never commit it)")
    print(f"📤 Public key:  {public_path} (commit this so others can share with you)")
    print(f"   Fingerprint: {fingerprint(private_key.public_key())}")


def load_recipients(recipients_dir='recipients'):
    """Load every *.pem public key in recipients_dir as {name: public_key}."""
    recipients = {}
    for filename in sorted(os.listdir(recipients_dir)):
        if not filename.endswith('.pem'):
            continue
        with open(os.path.join(recipients_dir, filename), 'rb') as f:
            key = serialization.load_pem_public_key(f.read())
        if not isinstance(key, rsa.RSAPublicKey):
            raise ValueError(f"{filename} is not an RSA public key")
        if key.key_size < MIN_RSA_KEY_SIZE:
            raise ValueError(f"{filename} is only {key.key_size} bits; need at least {MIN_RSA_KEY_SIZE}")
        recipients[filename[:-len('.pem')]] = key
    if not recipients:
        raise ValueError(f"No public keys found in {recipients_dir}/")
    return recipients


def share_key(aes_key, recipients_dir='recipients', output_file='data/aes.key.shared'):
    """Encrypt the AES key for every recipient and save the result as JSON."""
    recipients = load_recipients(recipients_dir)
    entries = {}
    for name, public_key in recipients.items():
        entries[fingerprint(public_key)] = {
            "name": name,
            "wrapped_key": public_key.encrypt(aes_key, OAEP).hex(),
        }

    os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
    with open(output_file, 'w') as f:
        json.dump({
            "version": SHARED_FORMAT_VERSION,
            "algorithm": "RSA-OAEP-SHA256",
            "recipients": entries,
        }, f, indent=2)

    print(f"✅ AES key shared with: {', '.join(recipients)} -> {output_file}")


def unlock_key(private_key_file, shared_file='data/aes.key.shared', passphrase=None):
    """Recover the AES key from the shared file using your private key."""
    with open(private_key_file, 'rb') as f:
        private_key = serialization.load_pem_private_key(
            f.read(), password=passphrase.encode() if passphrase else None
        )

    with open(shared_file, 'r') as f:
        shared = json.load(f)
    if shared.get("version") != SHARED_FORMAT_VERSION:
        raise ValueError(f"Unsupported shared key format: {shared.get('version')}")

    entry = shared["recipients"].get(fingerprint(private_key.public_key()))
    if entry is None:
        raise PermissionError("The AES key was not shared with this private key")

    aes_key = private_key.decrypt(bytes.fromhex(entry["wrapped_key"]), OAEP)
    if len(aes_key) != 32:
        raise ValueError("Recovered key has the wrong length")
    return aes_key


def main():
    parser = argparse.ArgumentParser(description="Share the envguard AES key with RSA")
    sub = parser.add_subparsers(dest="command", required=True)

    p_gen = sub.add_parser("keygen", help="create your RSA key pair")
    p_gen.add_argument("name", help="your name, e.g. moussa")

    p_share = sub.add_parser("share", help="encrypt data/aes.key for everyone in recipients/")
    p_share.add_argument("--key", default="data/aes.key")
    p_share.add_argument("--out", default="data/aes.key.shared")

    p_unlock = sub.add_parser("unlock", help="recover data/aes.key with your private key")
    p_unlock.add_argument("--private", required=True, help="path to your private key")
    p_unlock.add_argument("--shared", default="data/aes.key.shared")
    p_unlock.add_argument("--out", default="data/aes.key")

    args = parser.parse_args()

    if args.command == "keygen":
        passphrase = getpass.getpass("Passphrase for your private key (recommended, empty for none): ")
        if passphrase and passphrase != getpass.getpass("Repeat passphrase: "):
            parser.error("passphrases do not match")
        generate_keypair(args.name, passphrase=passphrase or None)

    elif args.command == "share":
        share_key(load_key(args.key), output_file=args.out)

    elif args.command == "unlock":
        passphrase = getpass.getpass("Passphrase for your private key (empty if none): ")
        aes_key = unlock_key(args.private, args.shared, passphrase or None)
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        _write_private(args.out, (aes_key.hex() + '\n').encode())
        print(f"🔑 AES key restored to {args.out}")


if __name__ == "__main__":
    main()
