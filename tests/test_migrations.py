import sqlite3
import pytest

from takeoff.storage import migrations


def prepare_old_database(db):
    db.execute("DROP INDEX IF EXISTS results_one_per_page")
    db.execute(
        "CREATE TABLE IF NOT EXISTS schema_version "
        "(version INTEGER NOT NULL)"
    )
    db.execute("DELETE FROM schema_version")
    db.execute("INSERT INTO schema_version (version) VALUES (5)")


def test_migration_6_creates_unique_page_index(db):
    prepare_old_database(db)

    assert migrations.apply(db) == 6

    indexes = db.query("PRAGMA index_list(results)")
    unique_indexes = [row[1] for row in indexes if row[2] == 1]

    assert "results_one_per_page" in unique_indexes


def test_migration_6_preserves_existing_duplicates_on_failure(db):
    prepare_old_database(db)

    db.execute(
        "INSERT INTO results "
        "(receipt, job_id, page_no, area_sqft, source) "
        "VALUES (?, ?, ?, ?, ?)",
        ("old-1", "legacy-job", 1, 10.0, "vision"),
    )
    db.execute(
        "INSERT INTO results "
        "(receipt, job_id, page_no, area_sqft, source) "
        "VALUES (?, ?, ?, ?, ?)",
        ("old-2", "legacy-job", 1, 10.0, "vision"),
    )

    with pytest.raises(sqlite3.IntegrityError):
        migrations.apply(db)

    assert db.query_one(
        "SELECT COUNT(*) FROM results WHERE job_id = ?",
        ("legacy-job",),
    )[0] == 2

    assert migrations.current_version(db) == 5
