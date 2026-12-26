from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()

DUMMY_HASH_PASSWORD = password_hash.hash("dummy-non-hashed-password")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hash: str) -> bool:
    return password_hash.verify(password, hash)
