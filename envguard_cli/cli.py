"""
Author: Moussa Diallo
License: MIT
Description: The envguard-cli command line.

    envguard-cli init                      create the AES key
    envguard-cli encrypt [.env]            encrypt a .env file into .env.encrypted
    envguard-cli decrypt -o .env           decrypt back to a plain .env file
    envguard-cli run -- python app.py      run any command with the secrets loaded
    envguard-cli keygen NAME               create your RSA key pair
    envguard-cli share                     give the AES key to everyone in .envguard/recipients/
    envguard-cli unlock NAME               recover the AES key with your private key
    envguard-cli rotate                    new AES key, re-encrypt everything
    envguard-cli extract settings.py       pull secrets out of a Django settings.py
"""

import argparse
import getpass
import os
import sys

from . import __version__
from .decryptor import decrypt_file, decrypt_lines
from .defaults import ENCRYPTED_FILE, KEY_FILE, SHARED_FILE
from .encryptor import encrypt_file, encrypt_pairs
from .extractor import extract_secret_and_database
from .key_manager import save_key
from .key_sharing import generate_keypair, private_key_path, share_key, unlock_key
from .loader import get_key, load


def cmd_init(args):
    save_key(args.key_file)
    print(f"Key created: {args.key_file}")
    print("Never commit it. Make sure .envguard/aes.key is in your .gitignore.")


def cmd_encrypt(args):
    count = encrypt_file(args.input, args.output, get_key(args.key_file))
    print(f"Encrypted {count} values into {args.output}")
    print(f"You can now delete {args.input} and commit {args.output}.")


def cmd_decrypt(args):
    count = decrypt_file(args.input, args.output, get_key(args.key_file))
    print(f"Decrypted {count} values into {args.output} (plain text, don't commit it)")


def cmd_run(args):
    cmd = args.cmd[1:] if args.cmd[:1] == ["--"] else args.cmd
    if not cmd:
        sys.exit("envguard-cli run: missing command, e.g. envguard-cli run -- python app.py")
    load(args.input, args.key_file, override=True)
    os.execvp(cmd[0], cmd)


def cmd_keygen(args):
    passphrase = getpass.getpass("Passphrase for your private key (recommended, empty for none): ")
    if passphrase and passphrase != getpass.getpass("Repeat passphrase: "):
        sys.exit("Passphrases do not match")
    private_path, public_path, fp = generate_keypair(args.name, passphrase or None)
    print(f"Private key: {private_path} (keep it secret)")
    print(f"Public key:  {public_path} (commit it)")
    print(f"Fingerprint: {fp}")


def cmd_share(args):
    names = share_key(get_key(args.key_file), output_file=args.shared)
    print(f"AES key shared with: {', '.join(names)}")
    print(f"Commit {args.shared}.")


def cmd_unlock(args):
    private_file = args.private or private_key_path(args.name)
    passphrase = getpass.getpass("Passphrase for your private key (empty if none): ")
    aes_key = unlock_key(private_file, args.shared, passphrase or None)
    save_key(args.key_file, key=aes_key, force=True)
    print(f"AES key restored to {args.key_file}")


def cmd_rotate(args):
    old_key = get_key(args.key_file)
    values = list(decrypt_lines(args.input, old_key))

    # Write the new file next to the old one, and only swap once the new key is saved
    new_key = os.urandom(32)
    new_file = args.input + ".new"
    encrypt_pairs(values, new_file, new_key)
    try:
        save_key(args.key_file, key=new_key, force=True)
    except Exception:
        os.remove(new_file)
        raise
    os.replace(new_file, args.input)

    print(f"New key created and {len(values)} values re-encrypted.")
    if os.path.exists(args.shared):
        print("Run 'envguard-cli share' so your teammates get the new key.")


def cmd_extract(args):
    names = extract_secret_and_database(args.settings, args.output)
    print(f"Extracted {', '.join(names)} into {args.output}")


def build_parser():
    parser = argparse.ArgumentParser(description="Encrypt your .env secrets and share them safely.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    def add(name, func, help_text):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--key-file", default=KEY_FILE, help=f"AES key file (default: {KEY_FILE})")
        p.set_defaults(func=func)
        return p

    add("init", cmd_init, "create the AES key")

    p = add("encrypt", cmd_encrypt, "encrypt a .env file")
    p.add_argument("input", nargs="?", default=".env")
    p.add_argument("-o", "--output", default=ENCRYPTED_FILE)

    p = add("decrypt", cmd_decrypt, "decrypt back to a plain .env file")
    p.add_argument("-i", "--input", default=ENCRYPTED_FILE)
    p.add_argument("-o", "--output", required=True)

    p = add("run", cmd_run, "run a command with the secrets loaded")
    p.add_argument("-i", "--input", default=ENCRYPTED_FILE)
    p.add_argument("cmd", nargs=argparse.REMAINDER, metavar="-- command")

    p = add("keygen", cmd_keygen, "create your RSA key pair")
    p.add_argument("name")

    p = add("share", cmd_share, "encrypt the AES key for every recipient")
    p.add_argument("--shared", default=SHARED_FILE)

    p = add("unlock", cmd_unlock, "recover the AES key with your private key")
    p.add_argument("name", help="your name, as used with keygen")
    p.add_argument("--private", help="path to your private key, if not in ~/.envguard/keys/")
    p.add_argument("--shared", default=SHARED_FILE)

    p = add("rotate", cmd_rotate, "new AES key, re-encrypt everything")
    p.add_argument("-i", "--input", default=ENCRYPTED_FILE)
    p.add_argument("--shared", default=SHARED_FILE)

    p = add("extract", cmd_extract, "pull secrets out of a Django settings.py")
    p.add_argument("settings")
    p.add_argument("-o", "--output", default=".env")

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
    except (FileNotFoundError, FileExistsError, ValueError, PermissionError) as e:
        sys.exit(f"envguard-cli: {e}")


if __name__ == "__main__":
    main()
