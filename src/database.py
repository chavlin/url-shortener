import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/urlshortener",
)

# Engines are SQLAlchemy's way of
# interacting with various DB types.
# Unites ConnectionPool and Dialect (i.e. DB API)
engine = create_engine(DATABASE_URL)

# Factory for future connection instantiation:
SessionLocal = sessionmaker(bind=engine)
