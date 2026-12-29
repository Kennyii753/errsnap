import html
import re
import shlex
import subprocess
import os

from .runner import Result
from .sanitizer import Sanitizer


def truncate(text: str, limit: int) -> str:
    lines = text.splitlines()
    if len(lines) <= limit:
        return "\n".join(lines)
    head = limit // 4
    omitted = f"... ({len(lines) - limit} lines omitted) ..."
    return "\n".join(lines[:head] + [omitted] + lines[head - limit:])


def _block(text: str) -> str:
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}\n{text}\n{fence}"


def _inline(text: str) -> str:
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if text.startswith("`") or text.endswith("`") or (text.startswith(" ") and text.endswith(" ") and text.strip()) else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def format_report(command: list[str], result: Result, env: dict[str, str],
                  sanitizer: Sanitizer | None, style="github", max_lines=120) -> str:
    def clean(text: str) -> str:
        text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", text)
        return sanitizer.redact(text) if sanitizer else text

    join = subprocess.list2cmdline if os.name == "nt" else shlex.join
    cmd = join([sanitizer.argument(arg, command[i - 1] if i else "")
                for i, arg in enumerate(command)] if sanitizer else command)
    output = truncate(clean(result.output), max_lines)
    items = [(key, " ".join(clean(v).splitlines())) for key, v in env.items()]
    metadata = [f"{key}: {val}" for key, val in items]
    warning = "" if sanitizer else "> WARNING: Redaction disabled. Review before sharing.\n\n"
    counts = ", ".join(f"{k}={v}" for k, v in sorted(sanitizer.summary.items())) if sanitizer else "off"
    footer = f"Redactions: {counts or 'none'}"
    timing = f"Exit Code: {result.exit_code} | Duration: {result.duration:.2f}s"
    if style == "ai":
        return warning + _block("\n".join(["$ " + cmd, timing, " | ".join(metadata), output])) + f"\n{footer}\n"
    bullets = "\n".join(
        f"- {key}: {_inline(val)}" if key == "cwd" else "- " + html.escape(f"{key}: {val}", quote=False)
        for key, val in items
    )
    return warning + f"""## Command

{_block(cmd)}

**{timing}**

<details><summary>Output ({len(result.output.splitlines())} lines)</summary>

{_block(output)}

</details>

## Environment

{bullets}

---

{footer}
"""
