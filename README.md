# envguard

**envguard** is a Python tool to extract and encrypt sensitive environment variables from Django `settings.py` or `.env` files using AES-256 encryption. It helps secure your secret keys, database credentials, and other sensitive values — without disrupting your workflow.

## 🔐 Features

- Extracts `SECRET_KEY` and `DATABASES` config from Django settings
- Outputs to `.env` format
- Encrypts only the values using AES-256-GCM (authenticated: tampering is detected)
- Uses a fresh random nonce for every value
- Generates a secure key and saves it to a file readable only by you
- Shares the key with teammates using RSA (no secret ever sent in plain text)
- CLI-ready: coming soon with `argparse`
- MIT licensed and open for contributions

##  Example

### Original `.env`
```
SECRET_KEY = "django-insecurasdfasfe-*ysdcvbdfgdf,,sdfdlkjlskdjfl1f,dfgdffvr4o5)#q*s(m@uv_7$u#b%4(biypf=9s695m17nl*b"
DATABASE_ENGINE = 'django.db.backends.psysql'
DATABASE_NAME = 'xdfs_,jdjakdjkanxa'
DATABASE_USER = 'xfgsdfssdfklkfes'
DATABASE_PASSWORD = 'oisjdf_,sdfoijlk22343'
DATABASE_HOST = '24.283.17.952'
DATABASE_PORT = '3306'
DATABASE_OPTIONS = {'charset': 'utf8mb4', 'use_unicode': True}
```

### Encrypted Output
```
SECRET_KEY = ENC(f645f3b7d223a4fa86d77c70...)
DATABASE_ENGINE = ENC(19a2c476dd4ed89171...)
DATABASE_NAME = ENC(62c9f513c51a3880...)
DATABASE_USER = ENC(7ffb38cd9fa2a2e13e2...)
DATABASE_PASSWORD = ENC(9870a7fbb2f5ca3c5a7...)
DATABASE_HOST = ENC(a2e3675e98e841cbfe7...)
DATABASE_PORT = ENC(5c934a2a5fd374bc9b...)
DATABASE_OPTIONS = ENC(56c899f0dc2c3e2bfc9...)
```
---

##  Installation

First, create and activate a virtual environment:

```bash
python3 -m venv env
source env/bin/activate  # On Windows use: .\env\Scripts\activate
```
```bash
pip install cryptography
```
or
```bash
pip install -r requirements.txt
```
---

##  Quickstart

1. Extract sensitive values:
```bash
python extractor.py settings.py
```

2. Generate the key:
```bash
python key_manager.py
```

3. Encrypt:
```bash
python encryptor.py
```

4. Decrypt:
```bash
python decryptor.py
```

##  Sharing the key with your team (RSA)

The AES key is encrypted with each teammate's **public** RSA key (RSA-OAEP, 3072-bit).
Only their **private** key can unlock it, so no secret is ever sent in plain text.

1. Each teammate creates a key pair once, then commits `recipients/NAME.pem`:
```bash
python key_sharing.py keygen moussa
```

2. The key owner encrypts the AES key for everyone in `recipients/`:
```bash
python key_sharing.py share
```
Commit `data/aes.key.shared` and `data/.env_encrypted`.

3. A teammate recovers the AES key, then decrypts as usual:
```bash
python key_sharing.py unlock --private keys/moussa_private.pem
python decryptor.py
```

- **Add someone:** add their public key, run `share` again.
- **Remove someone:** delete their public key, generate a new AES key, re-encrypt, run `share` again.
- Check fingerprints with the person (printed by `keygen`) before trusting a new public key.

##  Next Goals

- [x] AES encryption
- [x] Clean `.env` extraction
- [x] Share the key with RSA
- [ ] Add `argparse` CLI support
- [ ] Publish to PyPI as `envguard`
- [ ] Add auto key rotation

## 🤝 Contribute

This project is open under the MIT License.

Take your time, understand the flow, and write the code yourself. The goal is to learn deeply, not copy blindly.

## 👤 Author

**Moussa Diallo**  
Aspiring DevSecOps Engineer | Builder | Learner

## License

MIT
