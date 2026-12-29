from errsnap import envinfo


def test_context(monkeypatch, tmp_path):
    calls = []

    def probe(cwd, name, *args):
        calls.append(name)
        return None

    monkeypatch.setattr(envinfo, "_probe", probe)
    info = envinfo.collect_environment(tmp_path)
    assert {"OS", "Python", "Shell", "cwd"} <= info.keys()
    assert calls == ["git"]
    for name in ("package.json", "requirements.txt", "Cargo.toml", "go.mod"):
        (tmp_path / name).touch()
    envinfo.collect_environment(tmp_path)
    assert calls[1:] == "python pip uv node npm pnpm rustc cargo go git".split()


def test_git(monkeypatch, tmp_path):
    responses = iter(["true", "main", "abc1234", " M a\0?? b\0"])
    monkeypatch.setattr(envinfo, "_probe", lambda *args: next(responses))
    assert envinfo.collect_environment(tmp_path)["Git"] == "main @ abc1234 (2 dirty files)"
