import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import __version__
from .clipboard import copy_to_clipboard
from .envinfo import collect_environment
from .formatter import format_report
from .runner import run_command
from .sanitizer import Sanitizer, load_patterns


def _issue(report: str) -> bool:
    gh = shutil.which("gh")
    if not gh:
        print("errsnap: gh unavailable", file=sys.stderr)
        return False
    try:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.md"
            path.write_text(report, encoding="utf-8")
            subprocess.run([gh, "issue", "create", "--body-file", str(path)], check=True)
        return True
    except (OSError, subprocess.SubprocessError):
        print("errsnap: gh issue create failed", file=sys.stderr)
        return False


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        usage="%(prog)s [OPTIONS] -- command [args ...]",
        description="Capture a Markdown report. Live stderr includes unredacted command output.",
        epilog="Returns the command exit code. Use an explicit shell for built-ins and pipelines.",
    )
    parser.add_argument("--version", action="version", version=f"errsnap {__version__}")
    parser.add_argument("--format", choices=["github", "ai"], default="github")
    parser.add_argument("--stdout", action="store_true", help="print instead of default clipboard")
    parser.add_argument("-o", "--output", type=Path, help="save UTF-8 Markdown")
    parser.add_argument("--no-clipboard", action="store_true")
    parser.add_argument("--no-redact", action="store_true")
    parser.add_argument("--redact-regex", action="append", default=[])
    parser.add_argument("--max-lines", type=int, default=120)
    parser.add_argument("--gh", action="store_true", help="run gh issue create")
    parser.add_argument("--exit-zero", action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    command = args.command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command or args.max_lines < 1:
        parser.error("provide a command and a positive --max-lines")

    try:
        cwd = Path.cwd()
        sanitizer = None if args.no_redact else Sanitizer(
            load_patterns(cwd / ".errsnapignore") + args.redact_regex
        )
    except (OSError, ValueError, re.error, OverflowError, RecursionError):
        parser.error("cannot read cwd or invalid redaction configuration")

    try:
        result = run_command(command)
        report = format_report(command, result, collect_environment(cwd),
                               sanitizer, args.format, args.max_lines)
        show = args.stdout
        if args.output:
            try:
                args.output.write_text(report, encoding="utf-8")
            except OSError as exc:
                print(f"errsnap: cannot save report ({exc.strerror})", file=sys.stderr)
                show = True
        if args.gh and not _issue(report):
            show = True
        if not (args.stdout or args.output or args.gh):
            show = True
            if not args.no_clipboard:
                ok, message = copy_to_clipboard(report)
                print(message, file=sys.stderr)
                show = not ok
        if show:
            sys.stdout.write(report)
        return 0 if args.exit_zero else result.exit_code
    except KeyboardInterrupt:
        return 130
