"""Creates a Draft Queue GitHub Pull Request for human-in-the-loop approval."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Iterable

import requests

from pipeline import settings


def _run_git(args: list[str], cwd: Path = settings.REPO_ROOT) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def open_draft_pr(
    branch_name: str,
    draft_files: Iterable[Path],
    title: str,
    body: str,
    *,
    dry_run: bool = False,
) -> str | None:
    """Commit pending draft files to a draft branch and open a GitHub Pull Request.

    Returns the created PR HTML URL, or None if dry_run / credentials are absent.
    """
    file_paths = [str(Path(p).resolve().relative_to(settings.REPO_ROOT)) for p in draft_files]
    if dry_run:
        return f"dry-run://pr/{branch_name}"

    if not settings.GITHUB_TOKEN or not settings.GITHUB_REPOSITORY:
        return None

    _run_git(["checkout", "-B", branch_name])
    _run_git(["add", *file_paths])
    _run_git(["commit", "-m", f"draft: {title}"])
    _run_git(["push", "-u", "origin", branch_name, "--force"])

    api_url = f"https://api.github.com/repos/{settings.GITHUB_REPOSITORY}/pulls"
    headers = {
        "Authorization": f"Bearer {settings.GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
    }
    payload = {
        "title": title,
        "head": branch_name,
        "base": settings.GITHUB_DEFAULT_BRANCH,
        "body": body,
    }
    resp = requests.post(api_url, headers=headers, json=payload, timeout=20)
    if resp.status_code == 422:
        # PR already exists for this branch; look it up
        existing = requests.get(
            api_url,
            headers=headers,
            params={"head": f"{settings.GITHUB_REPOSITORY.split('/')[0]}:{branch_name}", "state": "open"},
            timeout=20,
        )
        existing.raise_for_status()
        items = existing.json()
        return items[0]["html_url"] if items else None
    resp.raise_for_status()
    return resp.json().get("html_url")
