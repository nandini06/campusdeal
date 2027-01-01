import os
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@lru_cache
def session_factory():
    return sessionmaker(bind=create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True, hide_parameters=True))


def get_session():
    with session_factory()() as session:
        yield session
