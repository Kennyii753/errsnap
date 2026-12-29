import io
import sys

from errsnap.runner import run_command


def test_combined_output():
    stream = io.StringIO()
    result = run_command([sys.executable, "-c",
                          "import sys; print('out', flush=True); sys.stderr.write('err'); sys.exit(5)"], stream)
    assert result.exit_code == 5 and result.duration > 0
    assert result.output == stream.getvalue()
    assert result.output.splitlines() == ["out", "err"]


def test_missing():
    assert run_command(["errsnap-nonexistent-921546"]).exit_code == 127
