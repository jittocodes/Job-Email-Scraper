from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import get_settings
import subprocess
import sys

settings = get_settings()

engine = create_engine(settings.postgres_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency: yields a DB session, closes on exit."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def init_db():
    """Run Alembic migrations and seed default user on startup."""
    import subprocess
    result = subprocess.run(
        ["alembic", "upgrade", "head"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"[DB] Alembic migration failed:\n{result.stderr}", file=sys.stderr)
        raise RuntimeError("Database migration failed")
    print(f"[DB] Migrations applied:\n{result.stdout}")

    # Seed default user (id=1) for single-user mode
    with SessionLocal() as session:
        from app.models.models import User
        existing = session.get(User, 1)
        if not existing:
            session.add(User(id=1, email="local@autoapply.local"))
            session.commit()
            print("[DB] Default user seeded (id=1)")
