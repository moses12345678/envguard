from extractor import extract_secret_and_database
from key_manager import save_key, load_key
from encryptor import encrypt_file
from decryptor import decrypt_file

extract_secret_and_database("settings.py")
save_key()
key = load_key()
encrypt_file("data/sensitive_output.txt", "data/.env_encrypted", key)
decrypt_file("data/.env_encrypted", "data/.env_decrypted", key)
