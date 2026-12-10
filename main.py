import json
import re
import subprocess
import tempfile
import urllib.request
import urllib.error
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from analyzer import analyze_repo

app = FastAPI(title="GitHub Code Map")
app.mount("/static", StaticFiles(directory="static"), name="static")

GITHUB_URL_REGEX = re.compile(r"^https://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")
MAX_REPO_SIZE_KB = 50000  # 50 MB limit for public free-tier hosting


class AnalyzeRequest(BaseModel):
    repo_url: str


def check_repo_size(owner: str, repo: str):
    api_url = f"https://api.github.com/repos/{owner}/{repo}"
    req = urllib.request.Request(api_url, headers={"User-Agent": "github-code-map"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("size", 0) > MAX_REPO_SIZE_KB:
                raise HTTPException(
                    status_code=400,
                    detail="Repository is too large (>50 MB) for the public demo."
                )
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise HTTPException(status_code=404, detail="Repository not found or is private.")
    except urllib.error.URLError:
        pass  # Allow clone attempt if GitHub API is temporarily unreachable


@app.get("/")
def home():
    return FileResponse("static/index.html", headers={"Cache-Control": "no-store"})


@app.post("/api/analyze")
def analyze_github_repo(req: AnalyzeRequest):
    url = req.repo_url.strip()
    match = GITHUB_URL_REGEX.match(url)
    if not match:
        raise HTTPException(status_code=400, detail="Enter a valid public GitHub repository URL.")

    owner, repo = match.groups()
    check_repo_size(owner, repo)

    with tempfile.TemporaryDirectory() as tmp_dir:
        try:
            subprocess.run(
                [
                    "git",
                    "clone",
                    "--depth", "1",
                    "--config", "core.hooksPath=/dev/null",
                    f"https://github.com/{owner}/{repo}.git",
                    tmp_dir,
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=30,
            )
        except subprocess.TimeoutExpired:
            raise HTTPException(status_code=408, detail="Repository clone timed out.")
        except subprocess.CalledProcessError as e:
            raise HTTPException(status_code=400, detail=f"Failed to clone repo: {e.stderr}")

        return analyze_repo(tmp_dir)