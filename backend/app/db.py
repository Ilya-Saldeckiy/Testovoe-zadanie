import os
from pathlib import Path

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

MATERIALS = Path(__file__).resolve().parents[2] / "materials"
PDF = MATERIALS / "invoice-demo.pdf"
PUBLIC_NUMBER = "853933"
engine = create_async_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
sessions = async_sessionmaker(engine)
