from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase

JSONBType = JSON().with_variant(JSONB, "postgresql")


class Base(DeclarativeBase):
    pass
