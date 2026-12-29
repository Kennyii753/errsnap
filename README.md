# errsnap

**Turn any failing CLI command into a clean, redacted Markdown bug report — ready for GitHub Issues or AI assistants in one command.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20runtime-2ea44f)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[Why errsnap?](#why-errsnap) · [Key Features](#key-features) · [Installation](#installation) · [Quickstart & Demo](#quickstart--beforeafter-demo) · [CLI Options](#cli-options) · [Redaction Rules](#what-gets-redacted) · [中文简介](#中文简介)

---

## Why errsnap?

Every time a command blows up and you need help — whether opening a GitHub Issue, asking a teammate, or pasting into an AI assistant — you repeat the same tedious ritual:

1. Scroll back through a noisy terminal to copy the command, exit code, and stack trace.
2. Run four extra commands to check your OS, Python/Node/Rust/Go versions, shell, and `git` branch/commit.
3. Manually scrub API tokens, database URLs, local usernames, emails, and internal IPs so you don't leak secrets in public.
4. Wrap everything in Markdown fences and `<details>` blocks by hand.

**`errsnap` replaces all of that with a single prefix.** Run your command through `errsnap`, see its live output as usual, and walk away with a sanitized, structured Markdown report already on your clipboard.

---

## Key Features

- **Zero Runtime Dependencies**: Pure Python 3.10+ standard library. Fast startup, tiny footprint, nothing to break.
- **Live Terminal Passthrough**: Streams stdout/stderr live to your terminal while capturing combined output, exit code, and elapsed duration.
- **Deterministic, Reversible Redaction**: Masks tokens, passwords, URL credentials, home paths, emails, and non-loopback IPs with consistent numbered placeholders (`<TOKEN_1>`, `<SECRET_1>`, `<HOME>`, etc.) so repeated references stay traceable across the report. The mapping stays in memory for one run. Restoring `<HOME>` returns the first home seen.
- **Context-Aware Environment Detection**: Automatically records OS, Python, shell, `cwd`, and Git branch/commit/dirty count, plus probes language toolchains (`python`/`pip`/`uv`, `node`/`npm`/`pnpm`, `rustc`/`cargo`, `go`) only when matching project manifests exist.
- **GitHub & AI Output Templates**: Default `--format github` produces collapsible `<details>` Markdown built for GitHub Issues; `--format ai` produces a compact single-block prompt ideal for LLMs.
- **Smart Head + Tail Truncation**: Long logs are trimmed to `--max-lines` (default `120`), preserving the first 25% (setup/context) and last 75% (stack trace/failure) instead of blindly cutting off the end.
- **Cross-Platform Clipboard**: Automatically copies reports on Windows (`Set-Clipboard`), macOS (`pbcopy`), and Linux (`wl-copy`, `xclip`, `xsel`), with clean fallback to stdout.
- **Direct GitHub Issue Integration (`--gh`)**: Hand the redacted report straight to `gh issue create --body-file` without touching a browser.

---

## Installation

Install `errsnap` into an isolated CLI environment (recommended) or any Python 3.10+ environment:

```sh
# With uv (recommended)
uv tool install git+https://github.com/Kennyii753/errsnap.git

# With pipx
pipx install git+https://github.com/Kennyii753/errsnap.git

# With pip
python -m pip install git+https://github.com/Kennyii753/errsnap.git
```

Or install from a local clone:

```sh
git clone https://github.com/Kennyii753/errsnap.git
cd errsnap
python -m pip install .
```

You can invoke the CLI as `errsnap` or `python -m errsnap`.

---

## Quickstart & Before/After Demo

Prefix any failing command with `errsnap --`:

```sh
# Copy a redacted GitHub Issue report to clipboard (preserves command exit code)
errsnap -- pytest tests/test_auth.py -q

# Print a compact prompt for an AI assistant
errsnap --stdout --format ai -- npm run build

# Save the report to a file without touching the clipboard
errsnap -o bug-report.md --no-clipboard -- cargo test

# Open a GitHub Issue directly with gh CLI
errsnap --gh -- pytest tests/test_checkout.py -q
```

### Before (raw failing command & output)

```text
$ python deploy.py --token ghp_FAKE1234567890abcdef --env staging
Loading config from C:\Users\alice\projects\api\.env
Connecting to postgres://admin:Sup3rSecret!@10.24.0.15:5432/prod (fallback 127.0.0.1:5432)
Notifying ops-team@company.com with Bearer ghp_FAKE1234567890abcdef
RuntimeError: upstream returned HTTP 502 Bad Gateway
```

### After (`errsnap -- python deploy.py ...`)

````markdown
## Command

```
python deploy.py --token <TOKEN_1> --env staging
```

**Exit Code: 1 | Duration: 1.42s**

<details><summary>Output (4 lines)</summary>

```
Loading config from <HOME>\projects\api\.env
Connecting to postgres://<SECRET_1>@<IP_1>:5432/prod (fallback 127.0.0.1:5432)
Notifying <EMAIL_1> with Bearer <TOKEN_1>
RuntimeError: upstream returned HTTP 502 Bad Gateway
```

</details>

## Environment

- OS: Windows 11 (AMD64)
- Python: 3.11.9
- Shell: pwsh.exe
- cwd: `<HOME>\projects\api`
- python: Python 3.11.9
- uv: uv 0.6.0
- Git: main @ 7761e2d (1 dirty files)

---

Redactions: EMAIL=1, HOME=2, IP=1, SECRET=1, TOKEN=2
````

Notice how the same GitHub token appears as `<TOKEN_1>` in both the command and output, `127.0.0.1` is preserved while `10.24.0.15` is masked as `<IP_1>`, and the actual error (`HTTP 502 Bad Gateway`) remains crystal clear.

Need a compact snippet for ChatGPT / Claude / Gemini? Pass `--format ai`:

````markdown
```
$ python deploy.py --token <TOKEN_1> --env staging
Exit Code: 1 | Duration: 1.42s
OS: Windows 11 (AMD64) | Python: 3.11.9 | Shell: pwsh.exe | cwd: <HOME>\projects\api | python: Python 3.11.9 | uv: uv 0.6.0 | Git: main @ 7761e2d (1 dirty files)
Loading config from <HOME>\projects\api\.env
Connecting to postgres://<SECRET_1>@<IP_1>:5432/prod (fallback 127.0.0.1:5432)
Notifying <EMAIL_1> with Bearer <TOKEN_1>
RuntimeError: upstream returned HTTP 502 Bad Gateway
```
Redactions: EMAIL=1, HOME=2, IP=1, SECRET=1, TOKEN=2
````

---

## CLI Options

```text
errsnap [OPTIONS] -- command [args ...]
```

Place `errsnap` options before the wrapped command. The `--` separator is optional for unambiguous commands; use an explicit shell (`bash -c "..."` or `pwsh -Command "..."`) for shell built-ins and pipelines.

| Option | Default | Description |
| --- | --- | --- |
| `--format {github,ai}` | `github` | Output template: collapsible GitHub Markdown (`github`) or compact single-block AI prompt (`ai`). |
| `--stdout` | `false` | Print the report to stdout instead of copying to the clipboard. |
| `-o PATH`, `--output PATH` | — | Save the UTF-8 Markdown report to `PATH`. |
| `--no-clipboard` | `false` | Skip clipboard copy. Prints to stdout if neither `--stdout`, `-o`, nor `--gh` is set. |
| `--no-redact` | `false` | Disable redaction and prepend a visible warning banner. |
| `--redact-regex PATTERN` | — | Mask additional Python regex matches as `<SECRET_N>`. Repeatable. |
| `--max-lines N` | `120` | Maximum output lines to retain (keeps first 25% and last 75%; default 30 head + 90 tail). Must be `>= 1`. |
| `--gh` | `false` | Run `gh issue create --body-file` with the generated report. Falls back to stdout if `gh` fails. |
| `--exit-zero` | `false` | Exit with code `0` instead of returning the wrapped command's exit code. |
| `--version` | — | Print the installed `errsnap` version and exit. |
| `-h`, `--help` | — | Show usage and option summary. |

---

## What Gets Redacted

`errsnap` strips ANSI color/escape codes and applies layered redaction across the command arguments, captured output, and environment metadata:

| Category | Placeholder | What Is Matched | Preserved Diagnostics |
| --- | --- | --- | --- |
| **API Tokens & JWTs** | `<TOKEN_N>` | GitHub (`ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`, `github_pat_`), OpenAI/Anthropic (`sk-...`), Slack (`xox[baprs]-`), Stripe live (`sk_live_`, `rk_live_`), Google (`AIza...`), AWS Access Key IDs (`AKIA...`), JWTs (`eyJ...`), and `Bearer` values | Non-secret identifiers & error codes |
| **Secrets & CLI Flags** | `<SECRET_N>` | Key-value pairs, JSON fields, and `--flag` arguments for `token`, `api_key`/`api-key`, `password`/`passwd`/`pass`, `secret`/`secret_key`/`secret_access_key`, `authorization` (including `Basic` auth and quoted multi-word values) | Benign status messages like MySQL `(using password: YES)` |
| **URL Credentials** | `<SECRET_N>` | Embedded `user:pass` before `@` in URIs (`postgres://`, `https://`, `redis://`, etc.) | Protocol, hostname, port, and URL path |
| **Local Home Paths** | `<HOME>` | Windows (`C:\Users\<name>`, `D:/Users/<name>`) and Unix/macOS (`/Users/<name>`, `/home/<name>`), including spaces in usernames | Relative project paths after `<HOME>` |
| **Email Addresses** | `<EMAIL_N>` | Standard email addresses (`user@domain.tld`) | Package specifiers like `pkg@1.2.3` |
| **Non-Loopback IPv4** | `<IP_N>` | Public and private IPv4 addresses (e.g. `10.0.0.1`, `192.168.1.50`, `8.8.8.8`) | **Loopback & unspecified IPs (`127.x.x.x`, `0.0.0.0`)** and 4-part `pip` version strings (`pkg 1.2.3.4 requires ...`) |
| **Custom Rules** | `<SECRET_N>` | Regexes from `--redact-regex` and `.errsnapignore` | Everything outside your custom matches |

### Project-Specific Rules (`.errsnapignore`)

Create a `.errsnapignore` file in your working directory with one Python regular expression per line. Blank lines and `#` comments are ignored:

```text
# Mask internal customer & tenant IDs
INTERNAL-[A-Z0-9]{6}
acct_[0-9]{8}
```

---

## Privacy & Security Guarantee

- **Local and offline by default** — Report formatting and redaction run locally with no telemetry. The wrapped command and local tools can access the network. Only `--gh` asks GitHub CLI to submit the report.
- **Source privacy** — errsnap checks manifest names, reads optional `.errsnapignore` rules and queries Git and tool versions. It does not scan or upload source files itself. Command output may include source excerpts. Live stderr is unredacted. Review reports before sharing.
- **Explicit Redaction Audit Trail**: Every report ends with a deterministic summary (`Redactions: EMAIL=1, HOME=2, IP=1, SECRET=1, TOKEN=2`, `Redactions: none`, or `Redactions: off`) so you can verify at a glance what was masked.
- **Important Note on Live Output & Review**: Live command output streamed to your terminal (`stderr`) is **unredacted** so you can read it in real time; keep `stderr` separate from `stdout` when redirecting. Regex-based redaction is defense-in-depth and cannot catch every custom secret format — always review the generated report before sharing publicly or running `--gh`.

---

## 中文简介

**`errsnap` 是一个零运行时依赖的本地 CLI 工具：把任意报错命令一键转换为自动脱敏的 Markdown 排障报告，直接贴进 GitHub Issue 或发给 AI 排查。**

- **解决什么痛点**：每次报 Bug 或问 AI，都要手动复制命令和报错栈、补齐系统/语言/Git 版本、逐行删掉 Token/密码/本机用户名和内网 IP——现在只需在命令前加上 `errsnap --`。
- **核心特性**：
  - 纯 Python 3.10+ 标准库，**零第三方运行时依赖**，100% 本地离线运行，绝不读取或上传你的源码文件。
  - **实时透传输出**（终端照常看到实时日志），同时捕获退出码、耗时、完整输出与上下文环境（OS、Python、Shell、Git 状态及按项目清单自动探测的 `uv`/`node`/`cargo`/`go` 版本）。
  - **确定性脱敏**：自动隐藏常见 API Token / JWT / 密钥参数 / URL 密码 / 本机用户目录（`<HOME>`）/ 邮箱 / 非回环 IPv4（保留 `127.0.0.1` 与 `0.0.0.0`），相同敏感值映射为同一占位符方便对照排查，并支持 `.errsnapignore` 与 `--redact-regex` 自定义规则。
  - 支持 **GitHub Issue 折叠模板**（默认）、**AI 紧凑模板**（`--format ai`）、跨平台自动复制剪贴板，以及 `--gh` 一键调用 GitHub CLI 创建 Issue。
- **快速上手**：

```sh
# 安装
uv tool install git+https://github.com/Kennyii753/errsnap.git

# 捕获报错并自动复制到剪贴板（默认 GitHub Markdown 格式）
errsnap -- pytest tests/test_auth.py -q

# 输出精简版到终端，方便直接粘贴给 AI
errsnap --stdout --format ai -- npm run build

# 直接调用 gh 创建 GitHub Issue
errsnap --gh -- cargo test
```

---

## More Examples, Contributing & License

- **Usage Examples**: See [docs/usage_examples.md](docs/usage_examples.md) for end-to-end workflows covering `pytest`, `npm`, `--format ai`, `-o`, `--redact-regex`, and `--gh`.
- **Contributing**: Issues and pull requests are welcome! Run the test suite locally before submitting changes:

  ```sh
  uv run --no-project --python 3.11 --with pytest python -m pytest -v
  ```

- **License**: Released under the [MIT License](LICENSE).
