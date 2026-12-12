import os
from collections.abc import Iterator
from datetime import date
from pathlib import Path

from sqlalchemy import Boolean, Date, Integer, String, Text, create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


BASE_DIR = Path(__file__).resolve().parent


def database_url() -> URL | str:
    # DB_HOST 가 있으면 MySQL, 없으면 로컬 SQLite 파일 (MySQL 없이 docker run 하거나 로컬에서 띄울 때)
    host = os.environ.get("DB_HOST")
    if not host:
        data_dir = BASE_DIR / "data"
        data_dir.mkdir(exist_ok=True)
        return f"sqlite:///{data_dir / 'todo.db'}"
    # URL.create 는 비밀번호의 특수문자(@, / 등)를 알아서 인코딩한다
    return URL.create(
        "mysql+pymysql",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=host,
        port=int(os.environ.get("DB_PORT", "3306")),
        database=os.environ["DB_NAME"],
        query={"charset": "utf8mb4"},            # 한글·이모지 저장
    )


engine = create_engine(
    database_url(),
    pool_pre_ping=True,                          # MySQL 이 끊은 오래된 연결을 쓰기 전에 확인
    pool_recycle=3600,                           # MySQL wait_timeout 보다 먼저 연결을 새로 만든다
)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Todo(Base):
    __tablename__ = "todos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    priority: Mapped[str] = mapped_column(String(10), default="medium")
    stage: Mapped[str] = mapped_column(String(10), default="todo")


def get_session() -> Iterator[Session]:          # 요청마다 세션 하나 (FastAPI Depends 용)
    with SessionLocal() as session:
        yield session
