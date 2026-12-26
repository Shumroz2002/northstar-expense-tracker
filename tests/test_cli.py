import pytest

from expense_tracker.cli import main

CSV = """amount,category,date,payment_method,note
800,rent,2026-11-01,debit,November rent
3.10,coffee,2026-11-03,debit,
3.10,coffee,2026-11-03,debit,
650,electronics,2026-11-12,credit,
abc,food,2026-11-13,cash,bad row
"""


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    """Run one command in a temp folder. Each call reopens the database."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("NORTHSTAR_DB", raising=False)
    (tmp_path / "expenses.csv").write_text(CSV)

    def _run(*argv):
        code = main(list(argv))
        captured = capsys.readouterr()
        return code, captured.out + captured.err

    return _run


def test_expense_is_still_there_in_the_next_run(run):
    assert run("add", "12.50", "food", "--date", "2026-11-05", "--note", "lunch")[0] == 0
    out = run("list")[1]
    assert "lunch" in out
    assert "1 expenses, total 12.50" in out


def test_delete_removes_only_that_expense(run):
    first = run("add", "5", "food")[1].split()[1].rstrip(":")
    run("add", "7", "books")
    assert run("delete", first)[0] == 0
    out = run("list")[1]
    assert "books" in out
    assert "food" not in out


@pytest.mark.parametrize("bad_id", ["zzz", ""])
def test_delete_unknown_id_fails(run, bad_id):
    run("add", "5", "food")
    assert run("delete", bad_id)[0] == 2
    assert "1 expenses" in run("list")[1]


def test_ambiguous_id_deletes_nothing(run):
    for _ in range(17):  # 16 possible first characters, so two must match
        run("add", "5", "food")
    ids = [line[0] for line in run("list")[1].splitlines()[1:-1]]
    shared = next(c for c in ids if ids.count(c) > 1)
    code, out = run("delete", shared)
    assert code == 2
    assert "use more of it" in out
    assert "17 expenses" in run("list")[1]


def test_import_twice_adds_nothing_but_keeps_real_repeats(run):
    assert "Imported 4 expenses, skipped 0" in run("import", "expenses.csv")[1]
    assert "Imported 0 expenses, skipped 4" in run("import", "expenses.csv")[1]
    assert "2 expenses, total 6.20" in run("list", "--category", "Coffee")[1]


def test_report_uses_saved_budget(run):
    run("import", "expenses.csv")
    run("budget", "1000")
    out = run("report", "2026-11")[1]
    assert "1456.20 (over budget)" in out
    assert "WARNING: Large expense without note" in out


def test_report_by_method_and_empty_month(run):
    run("import", "expenses.csv")
    assert "credit" in run("report", "2026-11", "--by", "method")[1]
    assert run("report", "2026-10") == (0, "2026-10: 0.00 (no budget)\n")


def test_list_filters_by_month(run):
    run("import", "expenses.csv")
    assert run("list", "--month", "2026-10")[1] == "No expenses found\n"


def test_export_reads_back_the_same(run):
    run("import", "expenses.csv")
    assert run("export", "backup.csv")[0] == 0
    assert "Imported 0 expenses, skipped 4" in run("import", "backup.csv")[1]


def test_export_never_overwrites(run):
    assert run("export", "expenses.csv")[0] == 2


@pytest.mark.parametrize("name", ["missing.csv", "../outside.csv"])
def test_import_bad_path_fails(run, name):
    assert run("import", name)[0] == 2


@pytest.mark.parametrize(
    "argv",
    [[], ["add", "nan", "food"], ["add", "5", "food", "--date", "nope"], ["report", "2026-13"]],
)
def test_bad_input_shows_usage(run, argv):
    with pytest.raises(SystemExit) as exit_info:
        run(*argv)
    assert exit_info.value.code == 2
