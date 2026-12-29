# errsnap

Turn a failed command into a Markdown bug report. Requires Python 3.10+ and
has no third-party runtime dependencies.

## Quickstart

From the repository root, install into your active Python environment.

```sh
python -m pip install .
errsnap -- python -c "import sys; print('token=ghp_FAKE123'); sys.exit(1)"
errsnap --stdout --format ai -- python --version
```

The first example copies a report to the clipboard and returns exit code 1.
If copying fails, errsnap prints the report to stdout. You can also invoke
it with `python -m errsnap`.

## Why errsnap?

- Capture the command, combined output, exit code and elapsed time in one run.
- Include the OS, Python version, working directory, Git state and tool
  versions relevant to project manifests.
- Keep the beginning and end of long logs and replace repeated credentials
  with consistent placeholders.

## Before and after redaction

Before

```text
fail token=ghp_FAKE123 at C:\Users\alice\app.py
```

After

```text
fail token=<TOKEN_1> at <HOME>\app.py
```

**Live command output on stderr is unredacted.** Keep stderr separate from
stdout when saving reports. Review reports before sharing, especially before
using `--gh`. Pattern matching can miss secrets. Add project-specific patterns
to `.errsnapignore` in the working directory, one Python regex per line.
Blank lines and lines starting with `#` are ignored.

## CLI options

`errsnap [OPTIONS] -- command [args ...]`

Place options before the command. The separator is optional for unambiguous
commands. Use an explicit shell for pipelines or built-ins.

| Option | Effect |
| --- | --- |
| `--format github` or `--format ai` | Choose GitHub Markdown (default) or a compact prompt. |
| `--stdout` | Print the report instead of copying it. |
| `-o PATH`, `--output PATH` | Write UTF-8 Markdown to a file. |
| `--no-clipboard` | Skip copying. Print if no other destination is set. |
| `--no-redact` | Disable redaction and include a warning. |
| `--redact-regex PATTERN` | Mask additional matches. Repeat for multiple patterns. |
| `--max-lines N` | Keep N output lines, default 120 (first 30 and last 90). |
| `--gh` | Launch GitHub CLI issue creation with the report as the body. |
| `--exit-zero` | Return zero instead of the wrapped command's exit code. |
| `--version` | Print the installed version. |
| `-h`, `--help` | Show command help. |

See [usage examples](docs/usage_examples.md) and the [MIT license](LICENSE).
