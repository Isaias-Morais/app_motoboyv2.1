"""Fábrica de sessões SQLAlchemy vinculada ao engine da aplicação."""

from sqlalchemy.orm import sessionmaker

from backend.app.database.engine import engine

SessionLocal = sessionmaker(bind=engine)
