from __future__ import annotations

import base64
import hashlib
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com"


def git_output(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8").strip()


def gh_output(*args: str) -> str:
    return subprocess.check_output(["gh", *args], cwd=ROOT, text=True, encoding="utf-8").strip()


def get_repo() -> str:
    url = git_output("remote", "get-url", "origin")
    if url.startswith("https://github.com/"):
        return url.removeprefix("https://github.com/").removesuffix(".git")
    if url.startswith("git@github.com:"):
        return url.removeprefix("git@github.com:").removesuffix(".git")
    raise RuntimeError(f"无法识别 GitHub 仓库地址: {url}")


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def main() -> int:
    token = gh_output("auth", "token")
    repo = get_repo()
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    client = httpx.Client(base_url=API, headers=headers, timeout=90)

    def request(method: str, url: str, **kwargs):
        response = None
        for attempt in range(5):
            try:
                response = client.request(method, url, **kwargs)
                if response.status_code < 500 and response.status_code != 429:
                    return response
                print(f"retry {method} {url}: HTTP {response.status_code}", flush=True)
            except Exception as exc:
                print(f"retry {method} {url}: {type(exc).__name__}", flush=True)
            time.sleep(1.8 * (attempt + 1))
        if response is None:
            raise RuntimeError(f"request failed: {method} {url}")
        return response

    def blob_exists(sha: str) -> bool:
        return request("GET", f"/repos/{repo}/git/blobs/{sha}").status_code == 200

    def upload_blob(sha: str, data: bytes) -> str:
        payload = {"content": base64.b64encode(data).decode("ascii"), "encoding": "base64"}
        for attempt in range(8):
            response = client.post(f"/repos/{repo}/git/blobs", json=payload)
            if response.status_code in (200, 201):
                return response.json()["sha"]
            if response.status_code in (403, 429):
                wait = 35 + attempt * 12
                print(f"rate limit; waiting {wait}s ({attempt + 1}/8)", flush=True)
                time.sleep(wait)
                continue
            if response.status_code >= 500:
                time.sleep(3 + attempt * 2)
                continue
            raise RuntimeError(f"blob upload failed {response.status_code}: {response.text[:300]}")
        raise RuntimeError("blob upload failed after retries")

    def publish_branch(branch: str, files: list[tuple[str, Path]], message: str) -> str:
        unique: dict[str, bytes] = {}
        entries: list[tuple[str, str]] = []
        for repo_path, local_path in files:
            data = local_path.read_bytes()
            sha = git_blob_sha(data)
            unique.setdefault(sha, data)
            entries.append((repo_path, sha))
        print(f"[{branch}] {len(entries)} files, {len(unique)} unique blobs", flush=True)
        with ThreadPoolExecutor(max_workers=6) as pool:
            exists = {sha: future.result() for sha, future in ((sha, pool.submit(blob_exists, sha)) for sha in unique)}
        missing = [(sha, data) for sha, data in unique.items() if not exists.get(sha)]
        print(f"[{branch}] reuse {len(unique) - len(missing)}, upload {len(missing)}", flush=True)
        for index, (sha, data) in enumerate(missing, 1):
            upload_blob(sha, data)
            if index % 20 == 0 or index == len(missing):
                print(f"[{branch}] uploaded {index}/{len(missing)} new blobs", flush=True)
            time.sleep(0.85)
        tree = [{"path": path, "mode": "100644", "type": "blob", "sha": sha} for path, sha in entries]
        tree_response = request("POST", f"/repos/{repo}/git/trees", json={"tree": tree})
        if tree_response.status_code not in (200, 201):
            raise RuntimeError(f"tree failed {tree_response.status_code}: {tree_response.text[:300]}")
        tree_sha = tree_response.json()["sha"]

        ref_response = request("GET", f"/repos/{repo}/git/ref/heads/{branch}")
        parents = [ref_response.json()["object"]["sha"]] if ref_response.status_code == 200 else []
        commit_response = request(
            "POST", f"/repos/{repo}/git/commits",
            json={"message": message, "tree": tree_sha, "parents": parents},
        )
        if commit_response.status_code not in (200, 201):
            raise RuntimeError(f"commit failed {commit_response.status_code}: {commit_response.text[:300]}")
        commit_sha = commit_response.json()["sha"]
        if ref_response.status_code == 200:
            update = request("PATCH", f"/repos/{repo}/git/refs/heads/{branch}", json={"sha": commit_sha, "force": True})
        else:
            update = request("POST", f"/repos/{repo}/git/refs", json={"ref": f"refs/heads/{branch}", "sha": commit_sha})
        if update.status_code not in (200, 201):
            raise RuntimeError(f"ref update failed {update.status_code}: {update.text[:300]}")
        print(f"[{branch}] commit {commit_sha}", flush=True)
        return commit_sha

    targets = set(sys.argv[1:]) or {"main", "gh-pages"}
    if "main" in targets:
        raw_paths = git_output("ls-files", "--cached", "--others", "--exclude-standard").splitlines()
        paths = sorted({line for line in raw_paths if line and (ROOT / line).is_file() and not line.startswith("frontend/dist/")})
        main_files = [(path, ROOT / path) for path in paths]
        publish_branch("main", main_files, "feat: launch Tunan ETL-Agent data integration platform")

    dist = ROOT / "frontend" / "dist"
    if "gh-pages" in targets:
        if not (dist / "index.html").exists():
            raise RuntimeError("frontend/dist 不存在，请先运行 cd frontend && npm run build:github")
        pages_files = [(str(path.relative_to(dist)).replace("\\", "/"), path) for path in sorted(dist.rglob("*")) if path.is_file()]
        publish_branch("gh-pages", pages_files, "deploy: publish Tunan ETL-Agent static demo")

    pages_payload = {"source": {"branch": "gh-pages", "path": "/"}}
    pages = request("GET", f"/repos/{repo}/pages")
    if pages.status_code == 404:
        pages = request("POST", f"/repos/{repo}/pages", json=pages_payload)
    else:
        pages = request("PUT", f"/repos/{repo}/pages", json=pages_payload)
    print(f"[pages] status={pages.status_code}", flush=True)
    if pages.status_code not in (200, 201, 204):
        raise RuntimeError(f"enable pages failed {pages.status_code}: {pages.text[:300]}")
    owner, name = repo.split("/", 1)
    print(f"https://{owner.lower()}.github.io/{name}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
