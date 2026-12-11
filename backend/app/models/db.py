"""Single SQLAlchemy session boundary. PostgreSQL in production, SQLite for local development."""
import os
from dotenv import load_dotenv

load_dotenv()  # .env is local-only; actual environment variables take priority.
from functools import lru_cache
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


@lru_cache(maxsize=1)
def get_engine():
    url = os.getenv('DATABASE_URL', 'sqlite:///./study_suspects.db')
    if url.startswith('postgresql://'):
        url = url.replace('postgresql://', 'postgresql+psycopg://', 1)
    if os.getenv('APP_ENV') == 'production' and url.startswith('sqlite'):
        raise RuntimeError('DATABASE_URL must use PostgreSQL in production')
    kwargs = {'connect_args': {'check_same_thread': False}} if url.startswith('sqlite:') else {}
    engine = create_engine(url, pool_pre_ping=True, **kwargs)
    if url.startswith('sqlite'):
        @event.listens_for(engine, 'connect')
        def enable_foreign_keys(connection, _record):
            connection.execute('PRAGMA foreign_keys=ON')
    return engine


def get_session():
    session = sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)()
    try:
        yield session
    finally:
        session.close()
