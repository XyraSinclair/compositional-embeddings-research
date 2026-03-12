from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional


class ResearchStore:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _init_schema(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS suite_runs (
                  run_id TEXT PRIMARY KEY,
                  suite_id TEXT NOT NULL,
                  title TEXT NOT NULL,
                  spec_path TEXT NOT NULL,
                  started_at TEXT NOT NULL,
                  completed_at TEXT,
                  status TEXT NOT NULL,
                  api_base TEXT NOT NULL,
                  api_key_source TEXT NOT NULL,
                  case_count INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS case_runs (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  run_id TEXT NOT NULL,
                  case_id TEXT NOT NULL,
                  description TEXT NOT NULL,
                  status TEXT NOT NULL,
                  started_at TEXT NOT NULL,
                  completed_at TEXT,
                  row_count INTEGER,
                  sql_path TEXT NOT NULL,
                  result_path TEXT NOT NULL,
                  handles_path TEXT NOT NULL,
                  error_text TEXT,
                  UNIQUE (run_id, case_id)
                );
                """
            )

    def start_suite_run(
        self,
        *,
        run_id: str,
        suite_id: str,
        title: str,
        spec_path: str,
        started_at: str,
        status: str,
        api_base: str,
        api_key_source: str,
        case_count: int,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO suite_runs (
                  run_id, suite_id, title, spec_path, started_at, status,
                  api_base, api_key_source, case_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (run_id, suite_id, title, spec_path, started_at, status, api_base, api_key_source, case_count),
            )

    def finish_suite_run(self, *, run_id: str, completed_at: str, status: str) -> None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE suite_runs SET completed_at = ?, status = ? WHERE run_id = ?",
                (completed_at, status, run_id),
            )

    def record_case_run(
        self,
        *,
        run_id: str,
        case_id: str,
        description: str,
        status: str,
        started_at: str,
        completed_at: Optional[str],
        row_count: Optional[int],
        sql_path: str,
        result_path: str,
        handles_path: str,
        error_text: Optional[str],
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO case_runs (
                  run_id, case_id, description, status, started_at, completed_at,
                  row_count, sql_path, result_path, handles_path, error_text
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    case_id,
                    description,
                    status,
                    started_at,
                    completed_at,
                    row_count,
                    sql_path,
                    result_path,
                    handles_path,
                    error_text,
                ),
            )

    def list_recent_runs(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                  sr.run_id,
                  sr.suite_id,
                  sr.title,
                  sr.started_at,
                  sr.completed_at,
                  sr.status,
                  sr.case_count,
                  COUNT(cr.id) AS recorded_cases,
                  SUM(CASE WHEN cr.status = 'ok' THEN 1 ELSE 0 END) AS ok_cases,
                  SUM(CASE WHEN cr.status = 'failed' THEN 1 ELSE 0 END) AS failed_cases
                FROM suite_runs sr
                LEFT JOIN case_runs cr ON cr.run_id = sr.run_id
                GROUP BY sr.run_id
                ORDER BY sr.started_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def load_suite_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as connection:
            suite_row = connection.execute(
                "SELECT * FROM suite_runs WHERE run_id = ?",
                (run_id,),
            ).fetchone()
            if suite_row is None:
                return None
            case_rows = connection.execute(
                "SELECT * FROM case_runs WHERE run_id = ? ORDER BY case_id",
                (run_id,),
            ).fetchall()
        return {
            "suite": dict(suite_row),
            "cases": [dict(row) for row in case_rows],
        }


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
