import re
from collections import Counter
from pathlib import Path

_TOKEN = re.compile(
    r"(?:gh[pousr]_|github_pat_|sk-|xox[baprs]-|[sr]k_live_)[\w-]+"
    r"|AIza[\w-]{35,}|AKIA[A-Z0-9]{16,}|eyJ[\w-]*\.eyJ[\w-]*\.[\w-]+"
)
_KEY = r"[\w-]*?(?:token|api[_-]?key|pass(?:word|wd)?|secret(?:_(?:access_)?key)?|authorization)"
_ASSIGN = re.compile(
    rf"""(?ix)(?P<prefix>
    (?:(?<![\w-])(?:{_KEY}["']?[ \t]*[:=][ \t]*|--?{_KEY}[ \t]+)
    (?:(?:bearer|basic)[ \t]+)?|\bbearer[ \t]+))
    (?:"(?P<double>(?:\\.|[^"\\\n])+)"|'(?P<single>(?:\\.|[^'\\\n])+)'
    |(?P<plain>[^\s"'&,;<>]+))"""
)
_URL = re.compile(r"(?<=://)[^/\s?#@]+(?=@)")
_HOME = re.compile(
    r"""(?i)(?:[a-z]:)?[\\/]+(?:users|home)[\\/]+"""
    r"""(?:[^\\/\r\n"'<>:]+(?=[\\/])|[^\\/\s"'<>:]+)"""
)
_EMAIL = re.compile(r"(?<![\w.%+-])[\w.%+-]+@(?:[\w-]+\.)+[a-zA-Z]{2,}\b")
_IP = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?!\d)")
_MARKER = re.compile(r"<(?:HOME|(?:SECRET|TOKEN|EMAIL|IP)_\d+)>")


def load_patterns(path: Path) -> list[str]:
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return []
    return [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]


class Sanitizer:
    """One mapping per report. Originals never leave memory."""

    def __init__(self, patterns=()):
        self.custom = [re.compile(pattern) for pattern in patterns]
        self.summary: Counter[str] = Counter()
        self._values: dict[str, str] = {}
        self._ids: Counter[str] = Counter()
        self._originals: dict[str, str] = {}

    def _replace(self, value: str, kind: str) -> str:
        if not value or _MARKER.fullmatch(value):
            return value
        if value not in self._values:
            self._ids[kind] += 1
            label = "<HOME>" if kind == "HOME" else f"<{kind}_{self._ids[kind]}>"
            self._values[value] = label
            self._originals.setdefault(label, value)
        label = self._values[value]
        self.summary[label[1:-1].split("_")[0]] += 1
        return label

    def restore(self, text: str) -> str:
        """Restore placeholders in memory. HOME denotes the first home seen."""
        return _MARKER.sub(lambda m: self._originals.get(m[0], m[0]), text)

    def _assignment(self, match: re.Match) -> str:
        # MySQL reports whether a password was supplied, without its value.
        if (match.string[max(0, match.start() - 7):match.start()].lower() == "(using "
                and re.fullmatch(r"password:\s*(?:yes|no)\)", match[0], re.I)):
            return match[0]
        value = match.lastgroup
        assert value
        raw = match[value]
        kind = "TOKEN" if _TOKEN.fullmatch(raw) or "bearer" in match["prefix"].lower() else "SECRET"
        start, end = match.span(value)
        return match[0][:start - match.start()] + self._replace(raw, kind) + match[0][end - match.start():]

    def argument(self, arg: str, previous: str) -> str:
        """Preserve argument boundaries before shell quoting can split secrets."""
        key = rf"--?{_KEY}"
        if re.fullmatch(key, previous, re.I):
            return self._replace(arg, "TOKEN" if _TOKEN.fullmatch(arg) else "SECRET")
        option, sep, value = arg.partition("=")
        if sep and re.fullmatch(key, option, re.I):
            return option + sep + self.argument(value, option)
        return self.redact(arg)

    def _ip(self, match: re.Match) -> str:
        # pip dependency diagnostics use “package X.Y.Z.W requires ...”.
        if (re.search(r"\b[\w.-]+[ \t]+$", match.string[max(0, match.start() - 100):match.start()])
                and re.match(r"[ \t]+requires\s+[\w.-]+[<>=!~]", match.string[match.end():match.end() + 128])):
            return match[0]
        parts = list(map(int, match[0].split(".")))
        if max(parts) > 255 or parts[0] == 127 or not any(parts):
            return match[0]
        return self._replace(match[0], "IP")

    def redact(self, text: str) -> str:
        for pattern in self.custom:
            text = pattern.sub(lambda m: self._replace(m[0], "SECRET"), text)
        text = _URL.sub(lambda m: self._replace(m[0], "SECRET"), text)
        text = _ASSIGN.sub(self._assignment, text)
        text = _HOME.sub(lambda m: self._replace(m[0], "HOME"), text)
        text = _TOKEN.sub(lambda m: self._replace(m[0], "TOKEN"), text)
        text = _EMAIL.sub(lambda m: self._replace(m[0], "EMAIL"), text)
        return _IP.sub(self._ip, text)
