"""Base declarativa compartilhada pelos modelos SQLAlchemy."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Classe base para mapeamento ORM das tabelas da aplicação."""
