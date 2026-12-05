# envlocker

[![PyPI version](https://img.shields.io/pypi/v/envlocker)](https://pypi.org/project/envlocker/)
[![Python versions](https://img.shields.io/pypi/pyversions/envlocker)](https://pypi.org/project/envlocker/)
[![Downloads](https://static.pepy.tech/badge/envlocker)](https://pepy.tech/project/envlocker)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**envlocker** encrypts the secrets in your `.env` file so you can commit them safely, and shares the key with your team using RSA. It helps secure your secret keys, database credentials, and other sensitive values — without disrupting your workflow.

## 🔐 Features

- Encrypts each value of your `.env` with AES-256-GCM (tampering is detected)
- Loads secrets straight into `os.environ`, decrypted in memory only
- Runs any program with the secrets loaded: `envlocker run -- your command`
- Shares the key with teammates using RSA, no secret ever sent in plain text
- Key rotation in one command
- Extracts `SECRET_KEY` and `DATABASES` from a Django `settings.py`
- MIT licensed and open for contributions

##  Installation

```bash
pip install envlocker
```

##  Quickstart

1. Create the key (stored in `.envlocker/aes.key`, never commit it):
```bash
envlocker init
```

2. Encrypt your `.env`:
```bash
envlocker encrypt
```
This creates `.env.encrypted`. Commit it and delete (or gitignore) `.env`.

3. Load the secrets in your app:
```python
import os
import envlocker

envlocker.load()
SECRET_KEY = os.environ["SECRET_KEY"]
```

Or run any command with the secrets loaded, in any language:
```bash
envlocker run -- python app.py
envlocker run -- npm start
```

On a server or in CI, set one variable instead of a key file:
```bash
export ENVLOCKER_KEY=<the hex key from .envlocker/aes.key>
```

### Encrypted output
```
SECRET_KEY = 4f1c9a0e2b...
DATABASE_PASSWORD = 9b27d1c84e...
```

##  Sharing the key with your team (RSA)

The AES key is encrypted with each teammate's **public** RSA key (RSA-OAEP, 3072-bit).
Only their **private** key can unlock it.

1. Each teammate creates a key pair once, then commits `.envlocker/recipients/NAME.pem`:
```bash
envlocker keygen moussa
```
The private key is saved in `~/.envlocker/keys/`, outside the project.

2. The key owner encrypts the AES key for everyone in `.envlocker/recipients/`:
```bash
envlocker share
```
Commit `.envlocker/aes.key.shared`.

3. A teammate recovers the AES key:
```bash
envlocker unlock moussa
```

- **Add someone:** add their public key, run `envlocker share`.
- **Remove someone:** delete their public key, run `envlocker rotate`, then `envlocker share`.
- Check fingerprints with the person (printed by `keygen`) before trusting a new public key.

##  All commands

| Command | What it does |
|---|---|
| `envlocker init` | create the AES key |
| `envlocker encrypt [.env]` | encrypt a `.env` file into `.env.encrypted` |
| `envlocker decrypt -o .env` | decrypt back to a plain `.env` file |
| `envlocker run -- CMD` | run a command with the secrets loaded |
| `envlocker keygen NAME` | create your RSA key pair |
| `envlocker share` | give the AES key to every recipient |
| `envlocker unlock NAME` | recover the AES key with your private key |
| `envlocker rotate` | new AES key, re-encrypt everything |
| `envlocker extract settings.py` | pull secrets out of a Django `settings.py` |

##  Development

```bash
git clone https://github.com/moses12345678/envguard
cd envguard
pip install -e ".[dev]"
pytest
```

##  Next Goals

- [x] AES encryption
- [x] Clean `.env` extraction
- [x] Share the key with RSA
- [x] CLI
- [x] Installable package
- [x] Key rotation
- [x] Publish to PyPI

## 🤝 Contribute

This project is open under the MIT License.

Take your time, understand the flow, and write the code yourself. The goal is to learn deeply, not copy blindly.

## 👤 Author

**Moussa Diallo**  
Aspiring DevSecOps Engineer | Builder | Learner

## License

MIT
