from errsnap.formatter import format_report, truncate
from errsnap.runner import Result
from errsnap.sanitizer import Sanitizer


def test_truncate():
    text = "\n".join(map(str, range(130)))
    lines = truncate(text, 120).splitlines()
    assert lines[29:32] == ["29", "... (10 lines omitted) ...", "40"]
    assert lines[-1] == "129"
    assert truncate(text, 1).endswith("\n129")


def test_formats():
    for style in ("github", "ai"):
        report = format_report(["cmd", "--password", "two words"], Result("```", 2, .5),
                               {"cwd": "/home/user/src"}, Sanitizer(), style)
        assert "words" not in report and "user" not in report
        assert "````" in report and "0.50s" in report
        assert ("<details>" in report) == (style == "github")
        if style == "github":
            assert "- cwd: `<HOME>/src`" in report
            assert "&lt;HOME&gt;" not in report
        else:
            assert "cwd: <HOME>/src" in report


def test_cwd_backticks_and_escaping():
    report = format_report(
        ["cmd"],
        Result("fail", 1, .1),
        {"OS": "Linux <custom>", "cwd": r"C:\Users\alice\project"},
        Sanitizer(),
        "github",
    )
    assert r"- cwd: `<HOME>\project`" in report
    assert "&lt;HOME&gt;" not in report
    assert "- OS: Linux &lt;custom&gt;" in report

    backtick_report = format_report(
        ["cmd"],
        Result("fail", 1, .1),
        {"cwd": "/home/user/`proj`"},
        Sanitizer(),
        "github",
    )
    assert "- cwd: `` <HOME>/`proj` ``" in backtick_report
