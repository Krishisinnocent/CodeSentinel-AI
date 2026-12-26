
import os
import re

import httpx
from dotenv import load_dotenv

load_dotenv()

GITHUB_API = "https://api.github.com"


def parse_github_url(repo_url: str) -> tuple[str, str]:
    """Accept standard GitHub repository URLs only."""

    pattern = (
        r"^https://github\.com/"
        r"([A-Za-z0-9_.-]+)/"
        r"([A-Za-z0-9_.-]+)/?$"
    )

    match = re.fullmatch(pattern, repo_url.strip())

    if not match:
        raise ValueError("Invalid GitHub repository URL")

    owner, repo = match.groups()
    repo = repo.removesuffix(".git")

    if not repo:
        raise ValueError("Repository name is required")

    return owner, repo


def get_repository_info(repo_url: str) -> dict:
    owner, repo = parse_github_url(repo_url)

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    response = httpx.get(
        f"{GITHUB_API}/repos/{owner}/{repo}",
        headers=headers,
        timeout=20.0,
        follow_redirects=False,
    )

    if response.status_code == 404:
        raise ValueError(
            "Repository not found or not accessible"
        )

    response.raise_for_status()
    data = response.json()

    return {
        "owner": data["owner"]["login"],
        "name": data["name"],
        "full_name": data["full_name"],
        "description": data["description"],
        "default_branch": data["default_branch"],
        "private": data["private"],
        "language": data.get("language"),
        "html_url": data["html_url"],
    }
