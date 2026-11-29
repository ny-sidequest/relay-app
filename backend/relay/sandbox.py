"""One SQLite file per browser. Reset copies the seed database again."""
import re
import shutil
import threading
import time
from contextlib import contextmanager, nullcontext
from functools import lru_cache

from sqlalchemy.pool import NullPool
from sqlmodel import Session, SQLModel, create_engine, select

from . import config, models as M
from .engines.curriculum import Curriculum, rows_from_files
from .school import populate

MAX_AGE_SECONDS = 48 * 3600
MAX_SANDBOXES = 500  # a public link must not fill the disk
SID = re.compile(r"^[0-9a-f]{32}$")

_locks: dict[str, threading.RLock] = {}
_locks_guard = threading.Lock()


def seed_path():
    return config.DATA_DIR / "seed.db"


def sandbox_dir():
    return config.DATA_DIR / "sandboxes"


def _engine(path):
    return create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False}, poolclass=NullPool)


def build_seed() -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    sandbox_dir().mkdir(exist_ok=True)
    tmp = config.DATA_DIR / "seed.db.tmp"
    tmp.unlink(missing_ok=True)
    engine = _engine(tmp)
    SQLModel.metadata.create_all(engine)
    rows = rows_from_files(config.SEED_DIR)
    with Session(engine) as s:
        for row in rows:
            table = M.CURRICULUM_TABLES[row["kind"]]
            s.add(table(id=row["id"], parent=row["parent"], order=row["order"], data=row["data"]))
        populate(s, Curriculum(rows))
        s.commit()
    engine.dispose()
    tmp.replace(seed_path())
    curriculum.cache_clear()
    cleanup()


@lru_cache(maxsize=1)
def curriculum() -> Curriculum:
    rows = []
    engine = _engine(seed_path())
    with Session(engine) as s:
        for kind, table in M.CURRICULUM_TABLES.items():
            rows += [{"kind": kind, "id": r.id, "parent": r.parent, "order": r.order, "data": r.data}
                     for r in s.exec(select(table))]
    engine.dispose()
    return Curriculum(rows)


def cleanup(max_age: int = MAX_AGE_SECONDS, keep: int = MAX_SANDBOXES) -> None:
    files = sorted(sandbox_dir().glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    for index, path in enumerate(files):
        if index >= keep or time.time() - path.stat().st_mtime > max_age:
            path.unlink(missing_ok=True)


def _lock(sid: str) -> threading.RLock:
    with _locks_guard:
        return _locks.setdefault(sid, threading.RLock())


def _path(sid: str):
    if not SID.match(sid):
        raise ValueError("bad sandbox id")
    return sandbox_dir() / f"{sid}.db"


def _copy_seed(path) -> None:
    """Copy then rename, so a reader never sees a half-written database."""
    tmp = path.with_suffix(".tmp")
    shutil.copyfile(seed_path(), tmp)
    tmp.replace(path)


def _ensure(sid: str):
    path = _path(sid)
    if not path.exists():
        with _lock(sid):
            if not path.exists():
                cleanup(keep=MAX_SANDBOXES - 1)
                _copy_seed(path)
    return path


@contextmanager
def session(sid: str, write: bool = False):
    """A session on this sandbox. Writes are serialised and bump the sync version.

    Reads don't take the lock, so polling stays live while a write waits on a language model.
    """
    with _lock(sid) if write else nullcontext():
        engine = _engine(_ensure(sid))
        try:
            with Session(engine, expire_on_commit=False) as s:
                yield s
                if write:
                    meta = s.get(M.SandboxMeta, 1)
                    meta.version += 1
                    s.add(meta)
                    s.commit()
        finally:
            engine.dispose()


def reset(sid: str, scenario: str | None = None) -> None:
    with _lock(sid):
        with session(sid) as s:
            meta = s.get(M.SandboxMeta, 1)
            version, keep = meta.version, scenario or meta.scenario
        _copy_seed(_path(sid))
        with session(sid) as s:
            meta = s.get(M.SandboxMeta, 1)
            meta.version, meta.scenario = version + 1, keep
            s.add(meta)
            s.commit()
