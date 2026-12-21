# scripts/migrate_to_supabase.py
# Переносит ВСЕ данные из текущей БД (DATABASE_URL) в Supabase.
#
# Использование:
#   cd backend
#   set DATABASE_URL=postgresql://tutor:tutor@localhost:5433/tutor_db   (источник)
#   python scripts/migrate_to_supabase.py "postgresql://postgres.xxxx:ПАРОЛЬ@aws-0-eu-central-1.pooler.supabase.com:5432/postgres"
#
# Целевая БД должна быть пустой (или содержать те же таблицы) — скрипт
# сначала создаёт схему (Base.metadata.create_all + мягкие миграции),
# затем копирует строки таблиц в порядке зависимостей.
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sqlalchemy import create_engine, MetaData, Table, text
from app.database import Base, ensure_schema
from app import models  # noqa: F401 — регистрация всех моделей
from app.database import engine as src_engine


def main(target_url: str):
    if target_url.startswith("postgresql://"):
        target_url = "postgresql+psycopg2://" + target_url[len("postgresql://"):]
    dst_engine = create_engine(target_url)

    # 1. Создаём схему в Supabase
    Base.metadata.create_all(bind=dst_engine)
    from app.database import _COLUMN_MIGRATIONS
    with dst_engine.begin() as conn:
        for stmt in _COLUMN_MIGRATIONS:
            conn.execute(text(stmt))
    print("Схема создана.")

    # 2. Копируем данные таблиц в порядке зависимостей (FK)
    src_meta = MetaData()
    src_meta.reflect(bind=src_engine)
    total = 0
    for table in Base.metadata.sorted_tables:
        src_table = src_meta.tables[table.name]
        with src_engine.connect() as sconn:
            rows = [dict(r._mapping) for r in sconn.execute(src_table.select())]
        if not rows:
            print(f"  {table.name}: 0 строк")
            continue
        with dst_engine.begin() as dconn:
            dconn.execute(table.insert(), rows)
        total += len(rows)
        print(f"  {table.name}: {len(rows)} строк")
    print(f"Готово. Скопировано строк: {total}.")
    print("Теперь поменяйте DATABASE_URL в .env на строку Supabase и перезапустите backend.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Укажите строку подключения Supabase аргументом.")
    main(sys.argv[1])
