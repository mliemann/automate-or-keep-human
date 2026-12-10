from placement.__main__ import main


def test_place_prints_every_task(capsys):
    assert main(["place"]) == 0
    out = capsys.readouterr().out
    assert "T01" in out and "T36" in out and "Keep human" in out


def test_report_writes_file(tmp_path):
    out = tmp_path / "results.md"
    assert main(["report", "--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "Results (seed 42, synthetic)" in text and "| T36 |" in text


def test_demo_writes_page(tmp_path):
    out = tmp_path / "index.html"
    assert main(["demo", "--out", str(out)]) == 0
    assert out.read_text(encoding="utf-8").startswith("<!doctype html>")
