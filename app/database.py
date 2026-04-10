import json
import hashlib
import os
from dataclasses import asdict
from typing import Any, Dict, List, Optional

import pymysql
from pymysql.cursors import DictCursor

from app.collector import SavedSearch


def get_connection(database: Optional[str] = None):
    return pymysql.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=database or os.getenv("DB_NAME"),
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
    )


def test_connection() -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT VERSION() AS version, DATABASE() AS db")
            row = cur.fetchone()
            print("Connected to MySQL successfully")
            print(f"MySQL version: {row['version']}")
            print(f"Current database: {row['db']}")
    finally:
        conn.close()


def init_db() -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
            CREATE TABLE IF NOT EXISTS saved_search_snapshot_runs (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                snapshot_date DATE NOT NULL UNIQUE,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                total_count INT NOT NULL,
                source_label VARCHAR(100) NULL
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS saved_search_snapshots (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                run_id BIGINT NOT NULL,
                snapshot_date DATE NOT NULL,
                name VARCHAR(255) NOT NULL,
                title TEXT NULL,
                owner VARCHAR(255) NULL,
                app VARCHAR(255) NULL,
                search MEDIUMTEXT NULL,
                is_scheduled TINYINT(1) NOT NULL,
                cron_schedule VARCHAR(255) NULL,
                earliest_time VARCHAR(255) NULL,
                latest_time VARCHAR(255) NULL,
                disabled TINYINT(1) NOT NULL,
                actions_json JSON NULL,
                alert_type VARCHAR(255) NULL,
                raw_conf_text MEDIUMTEXT NULL,
                content_hash CHAR(64) NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_snapshots_run
                    FOREIGN KEY (run_id) REFERENCES saved_search_snapshot_runs(id)
                    ON DELETE CASCADE,
                UNIQUE KEY uk_snapshot_date_name (snapshot_date, name),
                INDEX idx_snapshot_name (name)
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS saved_search_deltas (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                from_snapshot_date DATE NOT NULL,
                to_snapshot_date DATE NOT NULL,
                saved_search_name VARCHAR(255) NOT NULL,
                change_type VARCHAR(50) NOT NULL,
                field_name VARCHAR(255) NULL,
                old_value MEDIUMTEXT NULL,
                new_value MEDIUMTEXT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_delta_dates_name (
                    from_snapshot_date,
                    to_snapshot_date,
                    saved_search_name
                )
            )
            """)

            cur.execute("""
            CREATE TABLE IF NOT EXISTS saved_search_delta_llm_analysis (
                id BIGINT PRIMARY KEY AUTO_INCREMENT,
                from_snapshot_date DATE NOT NULL,
                to_snapshot_date DATE NOT NULL,
                saved_search_name VARCHAR(255) NOT NULL,
                summary TEXT NOT NULL,
                operational_impact TEXT NULL,
                risk_level VARCHAR(50) NULL,
                recommendations TEXT NULL,
                raw_llm_response MEDIUMTEXT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY uk_llm_analysis_dates_name (
                    from_snapshot_date,
                    to_snapshot_date,
                    saved_search_name
                )
            )
            """)
        conn.commit()
        print("Database tables initialized successfully")
    finally:
        conn.close()


def normalize_saved_search(saved_search: SavedSearch) -> Dict[str, Any]:
    data = asdict(saved_search)

    data["is_scheduled"] = 1 if data.get("is_scheduled") else 0
    data["disabled"] = 1 if data.get("disabled") else 0

    actions = data.get("actions") or []
    data["actions_json"] = json.dumps(actions, ensure_ascii=False, sort_keys=True)

    raw_lines = [
        f"[{data.get('name', '')}]",
        f"title = {data.get('title', '')}",
        f"search = {data.get('search', '')}",
        f"is_scheduled = {data.get('is_scheduled', 0)}",
        f"cron_schedule = {data.get('cron_schedule') or ''}",
        f"earliest_time = {data.get('earliest_time') or ''}",
        f"latest_time = {data.get('latest_time') or ''}",
        f"disabled = {data.get('disabled', 0)}",
        f"actions = {','.join(actions)}",
        f"alert_type = {data.get('alert_type') or ''}",
        f"owner = {data.get('owner') or ''}",
        f"app = {data.get('app') or ''}",
    ]
    data["raw_conf_text"] = "\n".join(raw_lines)

    fields_for_hash = {
        "name": data.get("name"),
        "title": data.get("title"),
        "owner": data.get("owner"),
        "app": data.get("app"),
        "search": data.get("search"),
        "is_scheduled": data.get("is_scheduled"),
        "cron_schedule": data.get("cron_schedule"),
        "earliest_time": data.get("earliest_time"),
        "latest_time": data.get("latest_time"),
        "disabled": data.get("disabled"),
        "actions_json": data.get("actions_json"),
        "alert_type": data.get("alert_type"),
    }

    data["content_hash"] = hashlib.sha256(
        json.dumps(fields_for_hash, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

    return data


def insert_snapshot_run(snapshot_date: str, total_count: int, source_label: Optional[str] = None) -> int:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO saved_search_snapshot_runs (snapshot_date, total_count, source_label)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    total_count = VALUES(total_count),
                    source_label = VALUES(source_label)
            """, (snapshot_date, total_count, source_label))

            cur.execute("""
                SELECT id
                FROM saved_search_snapshot_runs
                WHERE snapshot_date = %s
            """, (snapshot_date,))
            row = cur.fetchone()

        conn.commit()
        return row["id"]
    finally:
        conn.close()


def delete_snapshot_for_date(snapshot_date: str) -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM saved_search_snapshots
                WHERE snapshot_date = %s
            """, (snapshot_date,))
        conn.commit()
    finally:
        conn.close()


def insert_saved_search_snapshots(
    run_id: int,
    snapshot_date: str,
    saved_searches: List[SavedSearch],
) -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            sql = """
                INSERT INTO saved_search_snapshots (
                    run_id,
                    snapshot_date,
                    name,
                    title,
                    owner,
                    app,
                    search,
                    is_scheduled,
                    cron_schedule,
                    earliest_time,
                    latest_time,
                    disabled,
                    actions_json,
                    alert_type,
                    raw_conf_text,
                    content_hash
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    run_id = VALUES(run_id),
                    title = VALUES(title),
                    owner = VALUES(owner),
                    app = VALUES(app),
                    search = VALUES(search),
                    is_scheduled = VALUES(is_scheduled),
                    cron_schedule = VALUES(cron_schedule),
                    earliest_time = VALUES(earliest_time),
                    latest_time = VALUES(latest_time),
                    disabled = VALUES(disabled),
                    actions_json = VALUES(actions_json),
                    alert_type = VALUES(alert_type),
                    raw_conf_text = VALUES(raw_conf_text),
                    content_hash = VALUES(content_hash)
            """

            for item in saved_searches:
                data = normalize_saved_search(item)

                cur.execute(sql, (
                    run_id,
                    snapshot_date,
                    data.get("name"),
                    data.get("title"),
                    data.get("owner"),
                    data.get("app"),
                    data.get("search"),
                    data.get("is_scheduled"),
                    data.get("cron_schedule"),
                    data.get("earliest_time"),
                    data.get("latest_time"),
                    data.get("disabled"),
                    data.get("actions_json"),
                    data.get("alert_type"),
                    data.get("raw_conf_text"),
                    data.get("content_hash"),
                ))
        conn.commit()
    finally:
        conn.close()

def get_previous_snapshot_date(snapshot_date: str):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT snapshot_date
                FROM saved_search_snapshot_runs
                WHERE snapshot_date < %s
                ORDER BY snapshot_date DESC
                LIMIT 1
            """, (snapshot_date,))
            row = cur.fetchone()

        if not row:
            return None

        return str(row["snapshot_date"])
    finally:
        conn.close()


def get_snapshot_by_date(snapshot_date: str):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    snapshot_date,
                    name,
                    title,
                    owner,
                    app,
                    search,
                    is_scheduled,
                    cron_schedule,
                    earliest_time,
                    latest_time,
                    disabled,
                    actions_json,
                    alert_type,
                    raw_conf_text,
                    content_hash
                FROM saved_search_snapshots
                WHERE snapshot_date = %s
            """, (snapshot_date,))
            rows = cur.fetchall()

        result = {}
        for row in rows:
            result[row["name"]] = row
        return result
    finally:
        conn.close()


def delete_deltas_for_to_snapshot_date(snapshot_date: str) -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM saved_search_deltas
                WHERE to_snapshot_date = %s
            """, (snapshot_date,))
        conn.commit()
    finally:
        conn.close()


def insert_delta_rows(delta_rows):
    if not delta_rows:
        return

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            sql = """
                INSERT INTO saved_search_deltas (
                    from_snapshot_date,
                    to_snapshot_date,
                    saved_search_name,
                    change_type,
                    field_name,
                    old_value,
                    new_value
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            """

            for row in delta_rows:
                cur.execute(sql, (
                    row["from_snapshot_date"],
                    row["to_snapshot_date"],
                    row["saved_search_name"],
                    row["change_type"],
                    row.get("field_name"),
                    row.get("old_value"),
                    row.get("new_value"),
                ))
        conn.commit()
    finally:
        conn.close()

def get_delta_rows_by_to_snapshot_date(snapshot_date: str):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    id,
                    from_snapshot_date,
                    to_snapshot_date,
                    saved_search_name,
                    change_type,
                    field_name,
                    old_value,
                    new_value,
                    created_at
                FROM saved_search_deltas
                WHERE to_snapshot_date = %s
                ORDER BY saved_search_name, id
            """, (snapshot_date,))
            return cur.fetchall()
    finally:
        conn.close()


def delete_llm_analysis_for_to_snapshot_date(snapshot_date: str) -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM saved_search_delta_llm_analysis
                WHERE to_snapshot_date = %s
            """, (snapshot_date,))
        conn.commit()
    finally:
        conn.close()


def insert_llm_analysis_rows(rows):
    if not rows:
        return

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            sql = """
                INSERT INTO saved_search_delta_llm_analysis (
                    from_snapshot_date,
                    to_snapshot_date,
                    saved_search_name,
                    summary,
                    operational_impact,
                    risk_level,
                    recommendations,
                    raw_llm_response
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    summary = VALUES(summary),
                    operational_impact = VALUES(operational_impact),
                    risk_level = VALUES(risk_level),
                    recommendations = VALUES(recommendations),
                    raw_llm_response = VALUES(raw_llm_response)
            """

            for row in rows:
                cur.execute(sql, (
                    row["from_snapshot_date"],
                    row["to_snapshot_date"],
                    row["saved_search_name"],
                    row["summary"],
                    row.get("operational_impact"),
                    row.get("risk_level"),
                    row.get("recommendations"),
                    row.get("raw_llm_response"),
                ))
        conn.commit()
    finally:
        conn.close()

def get_llm_analysis_rows_by_snapshot_date(snapshot_date: str):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    from_snapshot_date,
                    to_snapshot_date,
                    saved_search_name,
                    summary,
                    operational_impact,
                    risk_level,
                    recommendations,
                    raw_llm_response
                FROM saved_search_delta_llm_analysis
                WHERE to_snapshot_date = %s
                ORDER BY saved_search_name
            """, (snapshot_date,))
            return cur.fetchall()
    finally:
        conn.close()


def get_high_risk_llm_analysis_rows_by_snapshot_date(snapshot_date: str):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    from_snapshot_date,
                    to_snapshot_date,
                    saved_search_name,
                    summary,
                    operational_impact,
                    risk_level,
                    recommendations,
                    raw_llm_response
                FROM saved_search_delta_llm_analysis
                WHERE to_snapshot_date = %s
                  AND LOWER(risk_level) = 'high'
                ORDER BY saved_search_name
            """, (snapshot_date,))
            return cur.fetchall()
    finally:
        conn.close()


def get_snapshot_row_by_date_and_name(snapshot_date: str, saved_search_name: str):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    snapshot_date,
                    name,
                    title,
                    owner,
                    app,
                    search,
                    is_scheduled,
                    cron_schedule,
                    earliest_time,
                    latest_time,
                    disabled,
                    actions_json,
                    alert_type,
                    raw_conf_text,
                    content_hash
                FROM saved_search_snapshots
                WHERE snapshot_date = %s
                  AND name = %s
                LIMIT 1
            """, (snapshot_date, saved_search_name))
            return cur.fetchone()
    finally:
        conn.close()