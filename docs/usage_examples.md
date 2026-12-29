# errsnap Usage Examples

`errsnap` wraps a failing command, redacts secrets/PII/local paths from its output, and formats the result as a Markdown bug report.

```text
errsnap [OPTIONS] -- <command...>
```

Options always go before `--`. Everything after `--` is passed unchanged to the wrapped command.

> Redaction markers in the excerpts below are written as `[REDACTED]`, `[REDACTED_PATH]`, `[REDACTED_TOKEN]`, etc. for readability; the actual marker text is whatever the installed version of errsnap emits. Output is clipped to `--max-lines` (default 120) unless you raise the limit.

## 1. Capture a pytest failure

```sh
errsnap -- pytest tests/test_auth.py::test_login_with_token -q
```

Raw output (excerpt):

```text
rootdir: C:/Users/alice/proj/service
>       resp = client.get("/me", headers={"Authorization": "Bearer ghp_FAKE1234567890abcdefghijklmnopqrstuv"})
E       AssertionError: assert 401 == 200
FAILED tests/test_auth.py::test_login_with_token - AssertionError: assert 401 == 200
```

Redacted report (excerpt):

````markdown
## Command
`pytest tests/test_auth.py::test_login_with_token -q`

**Exit Code:** 1
**Duration:** 3.42s

<details>
<summary>Output (18 lines)</summary>

```
rootdir: [REDACTED_PATH]
>       resp = client.get("/me", headers={"Authorization": "Bearer [REDACTED_TOKEN]"})
E       AssertionError: assert 401 == 200
FAILED tests/test_auth.py::test_login_with_token - AssertionError: assert 401 == 200
```
</details>

### Environment
- OS: Windows 11
- Shell: PowerShell 7.4
- Python: 3.12.1
- errsnap: 0.1.0

### Redacted
- 1 local path
- 1 API token
````

The failure line, assertion, and `3.12.1` version remain intact while the home path and GitHub PAT are removed.

## 2. Capture an npm build failure

```sh
errsnap -- npm run build
```

Raw output (excerpt):

```text
npm ERR! path /Users/bob/work/shop/web
Error: connect ECONNREFUSED 192.168.1.50:5432
env: DATABASE_URL=postgres://shop:FAKEshopPass789@db.example.com:5432/shop
```

Redacted report (excerpt):

````markdown
## Command
`npm run build`

**Exit Code:** 1
**Duration:** 2.18s

<details>
<summary>Output (24 lines)</summary>

```
npm ERR! path [REDACTED_PATH]
Error: connect ECONNREFUSED [REDACTED_IP]:5432
env: DATABASE_URL=postgres://shop:[REDACTED]@db.example.com:5432/shop
```
</details>

### Environment
- OS: macOS 14.5
- Shell: zsh
- Node.js: 20.11.1
- npm: 10.8.2
- errsnap: 0.1.0

### Redacted
- 2 local paths
- 1 private IP address
- 1 URL password
````

The database host `db.example.com` and port `5432` stay readable, while the macOS home paths, private IP, and URL password are masked.

## 3. Get a compact report for an AI assistant

Use `--format ai` for a shorter report that is easy to paste into an LLM prompt.

```sh
errsnap --format ai -- pytest tests/test_auth.py::test_login_with_token -q
```

Raw output (excerpt):

```text
rootdir: C:/Users/alice/proj/service
>       resp = client.get("/me", headers={"Authorization": "Bearer ghp_FAKE1234567890abcdefghijklmnopqrstuv"})
AssertionError: assert 401 == 200
```

Redacted AI-format report (excerpt):

````markdown
## Command
`pytest tests/test_auth.py::test_login_with_token -q`

**Exit Code:** 1

**Output:**
```
rootdir: [REDACTED_PATH]
>       resp = client.get("/me", headers={"Authorization": "Bearer [REDACTED_TOKEN]"})
AssertionError: assert 401 == 200
```

**Environment:** Windows 11, PowerShell 7.4, Python 3.12.1, errsnap 0.1.0

**Redacted:** 1 local path, 1 API token
````

This keeps the same redaction guarantees as the default GitHub format in a compact block with no collapsible section.

## 4. Save the report to a file with `-o`

```sh
errsnap -o report.md -- ./scripts/deploy.sh staging
```

Raw output (excerpt):

```text
[deploy] loading C:\Users\dave\proj\deploy\prod.env
[deploy] uploading build to https://deploy:FAKEhttpsPass456@git.example.com/org/repo.git
[deploy] notifying oncall@example.com
ERROR: upload failed: HTTP 401 Unauthorized
```

`report.md` (excerpt):

````markdown
## Command
`./scripts/deploy.sh staging`

**Exit Code:** 1
**Duration:** 4.05s

<details>
<summary>Output (11 lines)</summary>

```
[deploy] loading [REDACTED_PATH]
[deploy] uploading build to https://deploy:[REDACTED]@git.example.com/org/repo.git
[deploy] notifying [REDACTED_EMAIL]
ERROR: upload failed: HTTP 401 Unauthorized
```
</details>

### Environment
- OS: Linux (Ubuntu 24.04)
- Shell: bash 5.2
- errsnap: 0.1.0

### Redacted
- 1 local path
- 1 URL password
- 1 email address
````

`-o` / `--output` writes the same Markdown report to the given path, which is handy for attaching it to a ticket or archiving it as a CI artifact. Use `--no-clipboard` if you do not want the report copied to the clipboard as well.

## 5. Redact project-specific secrets with `--redact-regex`

`--redact-regex` is repeatable and adds your own patterns to the built-in redaction rules.

```sh
errsnap --redact-regex 'INTERNAL-[A-Z0-9]{6}' --redact-regex 'acct_[0-9]{8}' -- ./scripts/sync_billing.sh
```

Raw output (excerpt):

```text
[INFO] account acct_00421789 syncing to INTERNAL-9F3K2Q
[INFO] config C:\Users\dave\proj\billing\config.yaml
ERROR: sync failed: HTTP 502 Bad Gateway
```

Redacted report output (excerpt):

```text
[INFO] account [REDACTED] syncing to [REDACTED]
[INFO] config [REDACTED_PATH]
ERROR: sync failed: HTTP 502 Bad Gateway
```

Use single quotes around the pattern so `$`, `{`, `}` and `*` are not interpreted by your shell. Quote patterns consistently and combine them with the built-in rules for paths, tokens, email addresses, and private IPs.

## 6. File a GitHub Issue with `--gh`

```sh
errsnap --gh -- pytest tests/test_api.py::test_checkout -q
```

Raw output (excerpt):

```text
FAILED tests/test_api.py::test_checkout - FileNotFoundError: [Errno 2] No such file or directory: 'C:/Users/alice/proj/data/orders.csv'
```

After the wrapped command fails, errsnap creates an issue in the current repository through the GitHub CLI (`gh`). The issue body is the redacted Markdown report, for example `https://github.com/org/repo/issues/142`:

````markdown
## Command
`pytest tests/test_api.py::test_checkout -q`

**Exit Code:** 1
**Duration:** 1.27s

<details>
<summary>Output (9 lines)</summary>

```
FAILED tests/test_api.py::test_checkout - FileNotFoundError: [Errno 2] No such file or directory: '[REDACTED_PATH]'
```
</details>

### Environment
- OS: Windows 11
- Shell: PowerShell 7.4
- Python: 3.12.1
- errsnap: 0.1.0

### Redacted
- 1 local path
````

`--gh` requires an authenticated `gh` CLI and a GitHub repository in the current directory. If the command's non-zero exit status should not fail the enclosing CI step, add `--exit-zero` before `--`.

## Option quick reference

| Option | Purpose |
| --- | --- |
| `--format github\|ai` | Choose the default GitHub-style report or the compact AI report (default: `github`). |
| `--stdout` | Print the report to standard output. |
| `-o`, `--output <path>` | Write the report to a file. |
| `--no-clipboard` | Do not copy the report to the clipboard. |
| `--no-redact` | Disable built-in redaction (useful for debugging redaction rules locally). |
| `--redact-regex <pattern>` | Add a custom redaction regex; repeatable. |
| `--max-lines <int>` | Limit the captured/clipped output lines (default: `120`). |
| `--gh` | Create a GitHub Issue from the redacted report via `gh`. |
| `--exit-zero` | Exit `0` even when the wrapped command failed. |
| `--version` | Show the errsnap version. |
