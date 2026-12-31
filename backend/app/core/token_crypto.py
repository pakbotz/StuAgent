# File: token_crypto.py
# Author: Jaycob Pakingan
# Student ID: <your ID>
# Description: Encrypts and decrypts stored tokens

from cryptography.fernet import Fernet
from app.core.config import TOKEN_ENCRYPTION_KEY

def _cipher() -> Fernet:
    if not TOKEN_ENCRYPTION_KEY:
        raise RuntimeError("TOKEN_ENCRYPTION_KEY is missing from .env")
    try:
        return Fernet(TOKEN_ENCRYPTION_KEY)
    except ValueError:
        raise RuntimeError("TOKEN_ENCRYPTION_KEY is not a valid Fernet key")

def encrypt(text: str) -> str:
    return _cipher().encrypt(text.encode("utf-8")).decode("utf-8")

def decrypt(text: str) -> str:
    return _cipher().decrypt(text.encode("utf-8")).decode("utf-8")
