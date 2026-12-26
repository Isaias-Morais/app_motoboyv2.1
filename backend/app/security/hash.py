"""Hash e verificação de senhas com Argon2 e compatibilidade legada bcrypt."""

import bcrypt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_ph = PasswordHasher()
_BCRYPT_PREFIXES = ("$2a$", "$2b$", "$2y$")


def gerar_hash(senha: str) -> str:
    """Gera o hash Argon2 para uma senha em texto plano."""
    return _ph.hash(senha)


def verificar_senha(senha: str, hash: str) -> bool:
    """Verifica senha contra hash Argon2 ou bcrypt legado."""
    if hash.startswith(_BCRYPT_PREFIXES):
        try:
            return bcrypt.checkpw(senha.encode("utf-8"), hash.encode("utf-8"))
        except ValueError:
            return False

    try:
        return _ph.verify(hash, senha)
    except (VerifyMismatchError, InvalidHashError, VerificationError):
        return False


def precisa_rehash(hash: str) -> bool:
    """Indica se o hash é legado (bcrypt) ou precisa de re-hash Argon2."""
    if hash.startswith(_BCRYPT_PREFIXES):
        return True
    try:
        return _ph.check_needs_rehash(hash)
    except InvalidHashError:
        return False


DUMMY_HASH = gerar_hash("dummy-password-for-timing-mitigation")
