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

                CREATE TABLE IF NOT EXISTS judgment_imports (
                  import_id TEXT PRIMARY KEY,
                  run_id TEXT NOT NULL,
                  file_path TEXT NOT NULL,
                  imported_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS case_judgments (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  import_id TEXT NOT NULL,
                  run_id TEXT NOT NULL,
                  case_id TEXT NOT NULL,
                  rank INTEGER NOT NULL,
                  uri TEXT,
                  title TEXT,
                  source TEXT,
                  relevant INTEGER,
                  undesired_topic INTEGER,
                  note TEXT,
                  row_payload TEXT NOT NULL,
                  UNIQUE (import_id, run_id, case_id, rank)
                );

                CREATE TABLE IF NOT EXISTS campaign_runs (
                  campaign_run_id TEXT PRIMARY KEY,
                  campaign_id TEXT NOT NULL,
                  title TEXT NOT NULL,
                  campaign_path TEXT NOT NULL,
                  started_at TEXT NOT NULL,
                  completed_at TEXT,
                  status TEXT NOT NULL,
                  target_count INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS campaign_suite_runs (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  campaign_run_id TEXT NOT NULL,
                  target_id TEXT NOT NULL,
                  suite_path TEXT NOT NULL,
                  suite_run_id TEXT,
                  status TEXT NOT NULL,
                  notes TEXT NOT NULL,
                  error_text TEXT,
                  UNIQUE (campaign_run_id, target_id)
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
                  COUNT(DISTINCT cr.id) AS recorded_cases,
                  COUNT(DISTINCT CASE WHEN cr.status = 'ok' THEN cr.id END) AS ok_cases,
                  COUNT(DISTINCT CASE WHEN cr.status = 'failed' THEN cr.id END) AS failed_cases,
                  COUNT(DISTINCT cj.id) AS judged_rows
                FROM suite_runs sr
                LEFT JOIN case_runs cr ON cr.run_id = sr.run_id
                LEFT JOIN case_judgments cj ON cj.run_id = sr.run_id
                GROUP BY sr.run_id
                ORDER BY sr.started_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def start_campaign_run(
        self,
        *,
        campaign_run_id: str,
        campaign_id: str,
        title: str,
        campaign_path: str,
        started_at: str,
        status: str,
        target_count: int,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO campaign_runs (
                  campaign_run_id, campaign_id, title, campaign_path,
                  started_at, status, target_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (campaign_run_id, campaign_id, title, campaign_path, started_at, status, target_count),
            )

    def finish_campaign_run(self, *, campaign_run_id: str, completed_at: str, status: str) -> None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE campaign_runs SET completed_at = ?, status = ? WHERE campaign_run_id = ?",
                (completed_at, status, campaign_run_id),
            )

    def record_campaign_suite_run(
        self,
        *,
        campaign_run_id: str,
        target_id: str,
        suite_path: str,
        suite_run_id: Optional[str],
        status: str,
        notes: str,
        error_text: Optional[str],
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO campaign_suite_runs (
                  campaign_run_id, target_id, suite_path, suite_run_id, status, notes, error_text
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (campaign_run_id, target_id, suite_path, suite_run_id, status, notes, error_text),
            )

    def list_recent_campaign_runs(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                  cr.campaign_run_id,
                  cr.campaign_id,
                  cr.title,
                  cr.started_at,
                  cr.completed_at,
                  cr.status,
                  cr.target_count,
                  COUNT(DISTINCT csr.id) AS recorded_targets,
                  COUNT(DISTINCT CASE WHEN csr.status = 'ok' THEN csr.id END) AS ok_targets,
                  COUNT(DISTINCT CASE WHEN csr.status != 'ok' THEN csr.id END) AS non_ok_targets
                FROM campaign_runs cr
                LEFT JOIN campaign_suite_runs csr ON csr.campaign_run_id = cr.campaign_run_id
                GROUP BY cr.campaign_run_id
                ORDER BY cr.started_at DESC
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

    def list_judged_case_metrics(
        self,
        *,
        run_id: Optional[str] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        clauses = []
        params: List[Any] = []
        if run_id is not None:
            clauses.append("cj.run_id = ?")
            params.append(run_id)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as connection:
            rows = connection.execute(
                f"""
                SELECT
                  cj.run_id,
                  cj.case_id,
                  COUNT(*) AS judged_rows,
                  SUM(CASE WHEN cj.relevant = 1 THEN 1 ELSE 0 END) AS relevant_true,
                  SUM(CASE WHEN cj.undesired_topic = 1 THEN 1 ELSE 0 END) AS undesired_true,
                  ROUND(1.0 * SUM(CASE WHEN cj.relevant = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 4) AS relevant_rate,
                  ROUND(1.0 * SUM(CASE WHEN cj.undesired_topic = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 4) AS undesired_rate
                FROM case_judgments cj
                {where_sql}
                GROUP BY cj.run_id, cj.case_id
                ORDER BY cj.run_id DESC, cj.case_id
                LIMIT ?
                """,
                (*params, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def record_judgment_import(
        self,
        *,
        import_id: str,
        run_id: str,
        file_path: str,
        imported_at: str,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO judgment_imports (
                  import_id, run_id, file_path, imported_at
                ) VALUES (?, ?, ?, ?)
                """,
                (import_id, run_id, file_path, imported_at),
            )

    def record_case_judgments(
        self,
        *,
        import_id: str,
        run_id: str,
        case_id: str,
        rows: List[Dict[str, Any]],
    ) -> None:
        with self._connect() as connection:
            for row in rows:
                connection.execute(
                    """
                    INSERT OR REPLACE INTO case_judgments (
                      import_id, run_id, case_id, rank, uri, title, source,
                      relevant, undesired_topic, note, row_payload
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        import_id,
                        run_id,
                        case_id,
                        int(row["rank"]),
                        row.get("uri"),
                        row.get("title"),
                        row.get("source"),
                        _coerce_optional_bool(row.get("labels", {}).get("relevant")),
                        _coerce_optional_bool(row.get("labels", {}).get("undesired_topic")),
                        row.get("labels", {}).get("note"),
                        json.dumps(row, sort_keys=True),
                    ),
                )


def _coerce_optional_bool(value: Any) -> Optional[int]:
    if value is None:
        return None
    return 1 if bool(value) else 0


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
