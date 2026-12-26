"""RepositoryService: register repositories and clone them for analysis."""
from __future__ import annotations

import base64
import logging
import os
import re
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.project import Project
from app.models.repository import Repository
from app.models.user import User
from app.services.github_service import get_repository_info, parse_github_url

log = logging.getLogger("codesentinel.repository")

_BRANCH_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,99}$")


class InvalidRepositoryURL(ValueError):
    pass


class RepositoryNotFound(LookupError):
    pass


class CloneError(RuntimeError):
    pass


def get_or_create_default_project(db: Session) -> Project:
    """Find the first available project, or create a default user & project if none exists."""
    project = db.query(Project).first()
    if not project:
        user = db.query(User).first()
        if not user:
            user = User(email="default@codesentinel.dev", password_hash="placeholder_hash")
            db.add(user)
            db.commit()
            db.refresh(user)
        project = Project(name="Default Project", owner_id=user.id)
        db.add(project)
        db.commit()
        db.refresh(project)
    return project


class RepositoryService:
    # ------------------------------------------------------------------ register
    @staticmethod
    def get_or_create_from_url(db: Session, github_url: str, project_id: int | None = None) -> Repository:
        """Paste-a-URL entry point. Re-uses the repository row if this URL is already registered."""
        try:
            owner, name = parse_github_url(github_url.strip().rstrip("/"))
        except ValueError as exc:
            raise InvalidRepositoryURL(str(exc)) from exc
        canonical = f"https://github.com/{owner}/{name}"

        project_id = project_id or get_or_create_default_project(db).id
        existing = (
            db.query(Repository)
            .filter(Repository.project_id == project_id, Repository.github_url == canonical)
            .first()
        )
        if existing:
            return existing

        branch, language = "main", None
        try:
            info = get_repository_info(canonical)
            owner, name = info["owner"], info["name"]
            branch = info.get("default_branch") or branch
            language = info.get("language")
        except ValueError as exc:  # GitHub says 404 (missing, or private without a token)
            raise RepositoryNotFound(str(exc)) from exc
        except httpx.HTTPError as exc:
            # GitHub API hiccup / rate limit: still usable, the clone step falls back to the default branch.
            log.warning("GitHub metadata lookup failed for %s: %s", canonical, exc)

        repo = Repository(
            project_id=project_id, github_url=canonical, name=name, owner=owner,
            branch=branch, language=language,
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)
        return repo

    # ------------------------------------------------------------------ clone
    @staticmethod
    @contextmanager
    def cloned(repo: Repository) -> Iterator[Path]:
        """Shallow-clone the repository into a private temp dir; always delete it afterwards.

            with RepositoryService.cloned(repo) as path:
                run_analyzers(path)
        """
        base = Path(settings.CLONE_BASE_DIR or Path(tempfile.gettempdir()) / "codesentinel-clones")
        base.mkdir(parents=True, exist_ok=True)
        workdir = Path(tempfile.mkdtemp(prefix=f"repo-{repo.id}-", dir=base))
        try:
            target = workdir / "checkout"
            RepositoryService.clone(repo.github_url, repo.branch, target)
            yield target
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    @staticmethod
    def clone(github_url: str, branch: str | None, target: Path) -> None:
        try:
            parse_github_url(github_url)  # only https://github.com/<owner>/<repo>
        except ValueError as exc:
            raise InvalidRepositoryURL(str(exc)) from exc
        if branch and not _BRANCH_RE.match(branch):
            raise CloneError(f"Refusing suspicious branch name {branch!r}")

        try:
            RepositoryService._git_clone(github_url, branch, target)
        except CloneError:
            if not branch:
                raise
            # Stored branch may be wrong (e.g. "main" default on a "master" repo): use the remote default.
            log.warning("clone of branch %r failed, retrying with the default branch", branch)
            shutil.rmtree(target, ignore_errors=True)
            RepositoryService._git_clone(github_url, None, target)

        size_mb = _dir_size(target) / 1_048_576
        if size_mb > settings.MAX_REPO_SIZE_MB:
            raise CloneError(f"Repository is {size_mb:.0f} MB, above the {settings.MAX_REPO_SIZE_MB} MB limit")

    @staticmethod
    def _git_clone(github_url: str, branch: str | None, target: Path) -> None:
        cmd = [
            "git",
            "-c", "core.symlinks=false",       # symlinks become plain files: can't point outside the checkout
            "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
            "clone", "--depth", "1", "--single-branch", "--no-tags", "--quiet",
        ]
        if branch:
            cmd += ["--branch", branch]
        cmd += ["--", github_url, str(target)]

        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": os.environ.get("HOME", "/tmp"),
            "GIT_TERMINAL_PROMPT": "0",         # fail instead of hanging on a credentials prompt
            "GIT_LFS_SKIP_SMUDGE": "1",
        }
        for k in ("HTTPS_PROXY", "https_proxy", "SSL_CERT_FILE", "GIT_SSL_CAINFO", "REQUESTS_CA_BUNDLE", "NO_PROXY", "no_proxy"):
            if k in os.environ:
                env[k] = os.environ[k]
        token = os.getenv("GITHUB_TOKEN")
        if token:
            # Sent only to github.com, and kept out of argv (visible in `ps`) and out of .git/config.
            basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
            env.update(
                GIT_CONFIG_COUNT="1",
                GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",
                GIT_CONFIG_VALUE_0=f"AUTHORIZATION: basic {basic}",
            )
        try:
            proc = subprocess.run(
                cmd, env=env, capture_output=True, text=True, timeout=settings.CLONE_TIMEOUT_SECONDS, check=False
            )
        except subprocess.TimeoutExpired as exc:
            raise CloneError(f"git clone timed out after {settings.CLONE_TIMEOUT_SECONDS}s") from exc
        if proc.returncode != 0:
            msg = (proc.stderr or "").strip().splitlines()[-1:] or ["unknown error"]
            raise CloneError(f"git clone failed: {_scrub(msg[0], token)}")


def _scrub(text: str, token: str | None) -> str:
    return text.replace(token, "***") if token else text


def _dir_size(path: Path) -> int:
    total = 0
    for p in path.rglob("*"):
        if ".git" in p.parts:
            continue
        try:
            if p.is_file() and not p.is_symlink():
                total += p.stat().st_size
        except OSError:
            pass
    return total
