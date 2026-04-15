import os
from dotenv import load_dotenv

load_dotenv()

# Railway provides DATABASE_URL automatically when PostgreSQL is linked
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./deepgenelens_local.db")

# Fix Railway's postgres:// to postgresql:// (SQLAlchemy requires it)
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
