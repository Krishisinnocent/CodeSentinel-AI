import pytest

from app.services.repository_service import CloneError, InvalidRepositoryURL, RepositoryService


def test_clone_refuses_non_github_urls_and_odd_branches(tmp_path):
    with pytest.raises(InvalidRepositoryURL):
        RepositoryService.clone("https://evil.example/a/b", "main", tmp_path / "x")
    with pytest.raises(InvalidRepositoryURL):
        RepositoryService.clone("file:///etc", None, tmp_path / "x")
    with pytest.raises(CloneError):
        RepositoryService.clone("https://github.com/a/b", "--upload-pack=touch /tmp/pwned", tmp_path / "x")


def test_token_goes_into_environment_not_argv(monkeypatch, tmp_path):
    seen = {}

    class Done:
        returncode, stderr = 0, ""

    def fake_run(cmd, env, **kw):
        seen["cmd"], seen["env"] = cmd, env
        return Done()

    monkeypatch.setenv("GITHUB_TOKEN", "ghp_SECRETSECRETSECRETSECRETSECRET123456")
    monkeypatch.setattr("app.services.repository_service.subprocess.run", fake_run)
    RepositoryService._git_clone("https://github.com/a/b", "main", tmp_path / "t")
    assert not any("SECRET" in part for part in seen["cmd"])
    assert "--" in seen["cmd"] and seen["cmd"].index("--") < seen["cmd"].index("https://github.com/a/b")
    assert "extraheader" in seen["env"]["GIT_CONFIG_KEY_0"]
    assert "-c" in seen["cmd"] and "core.symlinks=false" in seen["cmd"]
