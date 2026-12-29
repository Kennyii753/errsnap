import codecs
import locale
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import TextIO


@dataclass(frozen=True)
class Result:
    output: str
    exit_code: int
    duration: float


def run_command(command: list[str], stream: TextIO | None = None) -> Result:
    """Keep live, unfiltered command output separate from report stdout."""
    start = time.monotonic()
    stream = stream if stream is not None else sys.stderr
    try:
        child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except OSError as exc:
        missing = isinstance(exc, FileNotFoundError)
        reason = "command not found" if missing else exc.strerror
        message = f"{command[0]}: {reason}\n"
        stream.write(message)
        return Result(message, 127 if missing else 126, time.monotonic() - start)

    chunks = []
    decoder = codecs.getincrementaldecoder(locale.getpreferredencoding(False))("replace")
    with child:
        assert child.stdout
        try:
            while True:
                data = child.stdout.read1(65536)
                text = decoder.decode(data, final=not data)
                chunks.append(text)
                stream.write(text)
                stream.flush()
                if not data:
                    break
        except BaseException:
            child.kill()
            raise
    code = child.returncode
    return Result("".join(chunks), code if code >= 0 else 128 - code, time.monotonic() - start)
