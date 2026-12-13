"""Generate a local report of Git candidates and excluded sensitive/runtime paths."""

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import mkdtemp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.quality import Image

EXCLUSIONS = (
    "data/studio/jobs.sqlite3", "data/studio/uploads/private.png", "data/advanced-review/headphones-45.png",
    "data/portfolio-local.md", ".env", "backend/.env.local", "credentials-private.json",
    "private.p12", "private.key", "models/model.safetensors", "models/video.gguf",
    "frontend/node_modules/package/index.js", "frontend/dist/index.html", "backend/__pycache__/store.pyc",
)
PATTERNS = {
    "literal provider token": rb"\bsk-(?:proj-)?[A-Za-z0-9_-]{16,}\b",
    "private key marker": rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "workspace-only host": rb"ws-[a-z0-9]{6,}\.cn-beijing",
    "user profile path": rb"[A-Za-z]:[\\/]Users[\\/][^\\/\s]+",
    "email address": rb"\b[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}\b",
}
TEXT = {".py", ".md", ".ts", ".tsx", ".css", ".html", ".mjs", ".ps1", ".json", ".txt"}


def main():
    parent = ROOT / "data/verification"
    parent.mkdir(parents=True, exist_ok=True)
    run = Path(mkdtemp(prefix="release-audit-", dir=parent))
    repo = run / "index.git"
    subprocess.run(["git", "init", "-q", "--bare", repo], check=True)
    git = ["git", "-c", "core.excludesFile=NUL", f"--git-dir={repo}", f"--work-tree={ROOT}"]
    files = [Path(name) for name in
             subprocess.check_output([*git, "ls-files", "-oz", "--exclude-standard"], cwd=ROOT).decode().split("\0")
             if name]
    ignored = subprocess.check_output([*git, "check-ignore", "--no-index", "--", *EXCLUSIONS], cwd=ROOT).decode().splitlines()
    assert sorted(ignored) == sorted(EXCLUSIONS), ignored
    assert {"README.md", "docs/portfolio/coffee-poster.png", "frontend/package-lock.json", "backend/main.py"} <= {
        path.as_posix() for path in files
    }
    secret = os.getenv("DASHSCOPE_API_KEY", "").encode()
    hashes, issues, sizes = {}, [], {}
    for path in files:
        content = (ROOT / path).read_bytes()
        name = path.as_posix()
        sizes[name] = len(content)
        if len(content) > 10 * 1024 * 1024:
            issues.append((name, "above release size limit"))
        if len(secret) >= 12 and secret in content:
            issues.append((name, "active credential from process environment"))
        if path.suffix in TEXT:
            for label, pattern in PATTERNS.items():
                if re.search(pattern, content, re.I):
                    issues.append((name, label))
        if path.suffix == ".png":
            with Image.open(ROOT / path) as photo:
                if photo.getexif() or set(photo.info)-{"dpi"}:
                    issues.append((name, "embedded image metadata"))
        if path.suffix == ".pdf" and re.search(rb"/(Author|Creator|Subject)\s*\(", content):
            issues.append((name, "PDF author / creator / subject metadata"))
        hashes.setdefault(hashlib.sha256(content).hexdigest(), []).append(name)
    report = {
        "files": len(files), "bytes": sum(sizes.values()), "largest": max(sizes.items(), key=lambda item: item[1]),
        "ignored": sorted(ignored), "issues": issues,
        "duplicates": [names for names in hashes.values() if len(names)>1], "candidate_files": sorted(sizes),
    }
    (run / "git-candidates.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(run.relative_to(ROOT))
    print({key: value for key, value in report.items() if key not in {"ignored", "candidate_files"}})
    assert not issues, issues


if __name__ == "__main__":
    main()
