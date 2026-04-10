from datetime import UTC, datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# --- ORM ---


class Base(DeclarativeBase):
    pass


class URL(Base):
    __tablename__ = "urls"

    ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    BASE = len(ALPHABET)
    ID_OFFSET = 100_000

    # See docs/DESIGN.md for detailed consideration:
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    long_url: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    short_code: Mapped[str | None] = mapped_column(String, nullable=True, unique=True)
    created_at: Mapped[datetime | None] = mapped_column(DateTime, default=lambda: datetime.now(UTC))

    @classmethod
    def encode(cls, n: int) -> str:
        """Encode a URL row ID as a short code (applies ID_OFFSET before base62 encoding)."""
        if n < 0:
            raise ValueError(f"encode() requires a non-negative integer, got {n}")
        n += cls.ID_OFFSET
        code = ""
        while n:
            code = cls.ALPHABET[n % cls.BASE] + code
            n //= cls.BASE
        return code

    @classmethod
    def decode(cls, s: str) -> int:
        """Decode a short code back to a URL row ID (removes ID_OFFSET after base62 decoding)."""
        if not s:
            raise ValueError("decode() requires a non-empty string")
        n = 0
        for char in s:
            n = n * cls.BASE + cls.ALPHABET.index(char)
        return n - cls.ID_OFFSET
