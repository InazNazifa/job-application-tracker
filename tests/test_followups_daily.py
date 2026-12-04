"""AC42, AC43: the daily follow-up file written by scripts/followups_daily.py."""

import importlib.util
from datetime import date
from pathlib import Path

from jobs import db, demo
from jobs.followups import due_followups

TODAY = date(2026, 12, 5)
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "followups_daily.py"

# scripts/ is not a package, so load the script as a module from its file.
spec = importlib.util.spec_from_file_location("followups_daily", SCRIPT)
daily = importlib.util.module_from_spec(spec)
spec.loader.exec_module(daily)


def sample_db(tmp_path: Path) -> Path:
    """A database file holding the made-up demo sample."""
    path = tmp_path / "jobs.db"
    conn = db.connect(path)
    demo.load_demo_data(conn, TODAY)
    conn.close()
    return path


def listed(text: str) -> set[tuple[str, str]]:
    """(company, role) of every item line in the file."""
    return {tuple(line[2:].split(" | ")[:2]) for line in text.splitlines()
            if line.startswith("- ")}


def test_file_lists_the_same_items_as_the_follow_ups_page(tmp_path):
    path = daily.write_followups_file(sample_db(tmp_path), tmp_path / "out", TODAY)
    assert path.name == "followups-2026-12-05.txt"
    text = path.read_text(encoding="utf-8")

    conn = db.connect(tmp_path / "jobs.db")
    due = due_followups(conn, TODAY)
    conn.close()
    on_page = {(item.company, item.role) for item in due.overdue + due.due_today}
    assert len(on_page) == 5  # 4 overdue, 1 due today in the sample
    assert listed(text) == on_page
    assert "Overdue (4)" in text and "Due today (1)" in text
    assert "7 days overdue" in text


def test_no_follow_ups_gives_the_message(tmp_path):
    empty = tmp_path / "empty.db"
    db.connect(empty).close()
    path = daily.write_followups_file(empty, tmp_path, TODAY)
    assert "No follow-ups due today" in path.read_text(encoding="utf-8")


def test_running_twice_on_one_day_replaces_the_file(tmp_path):
    db_path = sample_db(tmp_path)
    out = tmp_path / "out"
    first = daily.write_followups_file(db_path, out, TODAY).read_text(encoding="utf-8")
    second = daily.write_followups_file(db_path, out, TODAY).read_text(encoding="utf-8")
    assert first == second
    assert [p.name for p in out.iterdir()] == ["followups-2026-12-05.txt"]


def test_missing_database_gives_a_message_and_a_non_zero_exit(tmp_path, capsys):
    missing = tmp_path / "nowhere" / "jobs.db"
    code = daily.main(["--db", str(missing), "--output-dir", str(tmp_path / "out")])
    assert code == 1
    assert "No database found" in capsys.readouterr().err
    assert not missing.exists()  # no empty database created by mistake
    assert not (tmp_path / "out").exists()


def test_a_file_that_is_not_a_database_gives_a_message(tmp_path, capsys):
    not_db = tmp_path / "notes.db"
    not_db.write_text("this is not a database", encoding="utf-8")
    assert daily.main(["--db", str(not_db), "--output-dir", str(tmp_path)]) == 1
    assert "Cannot read the database" in capsys.readouterr().err


def test_main_writes_the_file_for_today(tmp_path, capsys):
    out = tmp_path / "out"
    assert daily.main(["--db", str(sample_db(tmp_path)), "--output-dir", str(out)]) == 0
    assert (out / f"followups-{date.today().isoformat()}.txt").is_file()
    assert "Wrote" in capsys.readouterr().out
