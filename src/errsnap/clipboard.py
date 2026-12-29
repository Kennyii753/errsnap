import os
import shutil
import subprocess
import sys


def copy_to_clipboard(text: str) -> tuple[bool, str]:
    data = text.encode("utf-8", "replace")
    if sys.platform == "win32":
        script = (
            "$ErrorActionPreference='Stop';"
            "[Console]::InputEncoding=[Text.Encoding]::UTF8;"
            "Set-Clipboard -Value ([Console]::In.ReadToEnd())"
        )
        commands = [["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script]]
    elif sys.platform == "darwin":
        commands = [["pbcopy"]]
    else:
        commands = [["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-ib"]]
    for name, *args in commands:
        path = shutil.which(name)
        if not path:
            continue
        try:
            subprocess.run([path, *args], input=data, check=True, timeout=5,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           env={**os.environ, "LC_CTYPE": "en_US.UTF-8"})
            return True, "Report copied to clipboard."
        except (OSError, subprocess.SubprocessError):
            continue
    return False, "Clipboard unavailable."
