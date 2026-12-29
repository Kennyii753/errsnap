import pytest

from errsnap.sanitizer import Sanitizer, load_patterns


@pytest.mark.parametrize("token", [
    *(f"gh{x}_abc123" for x in "pousr"),
    "github_pat_123", "sk-123", "sk-ant-test", "sk-proj-test",
    "AIza" + "a"*35, "AKIA" + "X"*16, "sk_live_abc", "rk_live_abc",
    "eyJ123.eyJabc.xyz", *("xox" + x + "-123" for x in "baprs"),
])
def test_tokens(token):
    s = Sanitizer()
    original = f"{token}\ntoken={token}"
    assert s.redact(original) == "<TOKEN_1>\ntoken=<TOKEN_1>"
    assert s.summary == {"TOKEN": 2}
    assert s.restore("<TOKEN_1>") == token


@pytest.mark.parametrize("home", [r"C:\Users\Alice", "D:/Users/bob", "/Users/j", "/home/z"])
def test_home(home):
    assert Sanitizer().redact(home + "/src") == "<HOME>/src"


def test_credentials():
    text = """https://user:pass@host/path password="two words" api_key=abc
Authorization: Bearer example
Authorization: Basic def
{"secret": "hello"}"""
    s = Sanitizer()
    clean = s.redact(text)
    for value in ["user:pass", "two words", "abc", "example", "def", "hello"]:
        assert value not in clean
    assert s.restore(clean) == text


def test_network():
    assert Sanitizer().redact("a@b.co 10.0.0.1:42 8.8.8.8") == "<EMAIL_1> <IP_1>:42 <IP_2>"
    safe = "pkg@1.2.3 127.0.0.1 0.0.0.0 999.0.0.0"
    assert Sanitizer().redact(safe) == safe


def test_ignore(tmp_path):
    path = tmp_path / ".errsnapignore"
    path.write_text("# comment\n\nabc[0-9]+")
    assert Sanitizer(load_patterns(path)).redact("abc123") == "<SECRET_1>"


def test_argument():
    s = Sanitizer()
    assert s.argument("--password=two words", "") == "--password=<SECRET_1>"
    assert s.argument("two words", "--password") == "<SECRET_1>"
    assert s.redact(r"C:\Users\Alice Doe\src") == r"<HOME>\src"
