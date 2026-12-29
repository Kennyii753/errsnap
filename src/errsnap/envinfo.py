import os
import platform
import shutil
import subprocess
from pathlib import Path

_GROUPS = {
    ("pyproject.toml", "requirements.txt"): ("python", "pip", "uv"),
    ("package.json",): ("node", "npm", "pnpm"),
    ("Cargo.toml",): ("rustc", "cargo"),
    ("go.mod",): ("go",),
}


def _probe(cwd: Path, name: str, *args: str) -> str | None:
    executable = shutil.which(name)
    if not executable:
        return None
    try:
        return subprocess.check_output(
            [executable, *args], cwd=cwd, timeout=2, stdin=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, encoding="utf-8", errors="replace",
        ).rstrip("\r\n")
    except (OSError, subprocess.SubprocessError):
        return None


def collect_environment(cwd: Path) -> dict[str, str]:
    """Raw values are sanitized together with command and output before formatting."""
    shell = os.getenv("SHELL") or os.getenv("COMSPEC") or "unknown"
    info = {
        "OS": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "Python": platform.python_version(),
        "Shell": Path(shell).name,
        "cwd": str(cwd),
    }
    for manifests, names in _GROUPS.items():
        if any((cwd / file).is_file() for file in manifests):
            for name in names:
                version = _probe(cwd, name, "version" if name == "go" else "--version")
                if version:
                    info[name] = version.splitlines()[0]

    if _probe(cwd, "git", "rev-parse", "--is-inside-work-tree") == "true":
        branch = _probe(cwd, "git", "branch", "--show-current") or "detached"
        commit = _probe(cwd, "git", "rev-parse", "--short", "HEAD") or "unborn"
        status = _probe(cwd, "git", "--no-optional-locks", "status", "--porcelain",
                        "--no-renames", "-z", "-uall")
        count = status.count("\0") if status is not None else "unknown"
        info["Git"] = f"{branch} @ {commit} ({count} dirty files)"
    return info
