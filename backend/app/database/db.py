"""Dependência FastAPI para fornecimento de sessão de banco de dados."""

from collections.abc import Generator

from sqlalchemy.orm import Session

from backend.app.database.session import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """Abre uma sessão SQLAlchemy por requisição e garante seu fechamento."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
