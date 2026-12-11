import copy
import os
from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ.setdefault(
    "MONGODB_URL",
    "mongodb://teste:teste@localhost:27017/?serverSelectionTimeoutMS=200",
)

from app.core.database import get_db, get_mongo_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.tutorial import Base  # noqa: E402

# Banco SQLite em arquivo temporario para os testes
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@dataclass
class _FakeDeleteResult:
    deleted_count: int


class _FakeMongoCursor:
    def __init__(self, docs: list[dict]):
        self._docs = docs

    def sort(self, field: str, direction: int = 1):
        self._docs = sorted(
            self._docs,
            key=lambda doc: doc.get(field) or "",
            reverse=direction < 0,
        )
        return self

    async def to_list(self, length=None):
        items = self._docs if length is None else self._docs[:length]
        return [copy.deepcopy(doc) for doc in items]


class FakeMongoCollection:
    def __init__(self):
        self.docs: dict[str, dict] = {}
        self.indexes: list[str] = []
        self.create_index_calls: int = 0

    async def create_index(self, field: str):
        self.create_index_calls += 1
        if field not in self.indexes:
            self.indexes.append(field)
        return field

    async def replace_one(
        self, filtro: dict, replacement: dict, upsert: bool = False
    ):
        key = filtro["_id"]
        if key in self.docs or upsert:
            self.docs[key] = copy.deepcopy(replacement)

    async def delete_one(self, filtro: dict) -> _FakeDeleteResult:
        key = filtro["_id"]
        removed = 1 if key in self.docs else 0
        self.docs.pop(key, None)
        return _FakeDeleteResult(deleted_count=removed)

    async def delete_many(self, filtro: dict) -> _FakeDeleteResult:
        condicao = filtro.get("_id", {})
        if "$nin" in condicao:
            validos = set(condicao["$nin"])
            orfaos = [k for k in self.docs if k not in validos]
            for k in orfaos:
                self.docs.pop(k, None)
            return _FakeDeleteResult(deleted_count=len(orfaos))
        return _FakeDeleteResult(deleted_count=0)

    async def find_one(self, filtro: dict) -> dict | None:
        key = filtro.get("_id")
        if key in self.docs:
            return copy.deepcopy(self.docs[key])
        return None

    def find(self, filtro: dict | None = None) -> _FakeMongoCursor:
        return _FakeMongoCursor(list(self.docs.values()))


class FakeMongoDatabase:
    def __init__(self):
        self._collections: dict[str, FakeMongoCollection] = {}

    def __getitem__(self, name: str) -> FakeMongoCollection:
        if name not in self._collections:
            self._collections[name] = FakeMongoCollection()
        return self._collections[name]


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def mongo_db():
    return FakeMongoDatabase()


@pytest.fixture(scope="function")
def client(db_session, mongo_db):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    def override_get_mongo_db():
        return mongo_db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_mongo_db] = override_get_mongo_db
    # Desativamos raise_server_exceptions para validar retornos de erro 500
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()
