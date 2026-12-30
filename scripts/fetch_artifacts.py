"""Download the trained networks, original results and recorded actions from Hugging Face into data/, and check every hash.

  uv run --with huggingface_hub python scripts/fetch_artifacts.py [--from LOCAL_COPY]

The repository id, revision and manifest hash are pinned in artifacts.lock.json under "huggingface".
"""
import hashlib, json, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
pin = json.loads((ROOT / "artifacts.lock.json").read_text())["huggingface"]
if sys.argv[1:2] == ["--from"]:
    shutil.copytree(Path(sys.argv[2]) / "data", ROOT / "data", dirs_exist_ok=True)
else:
    if not pin["revision"]:
        sys.exit("The artifacts have not been uploaded yet: no revision is pinned in artifacts.lock.json.")
    from huggingface_hub import snapshot_download
    snapshot_download(pin["repo_id"], repo_type="dataset", revision=pin["revision"], allow_patterns="data/*", local_dir=ROOT)
m = ROOT / "data/artifact_manifest.json"
assert sha(m) == pin["manifest_sha256"], "the manifest is not the pinned one"
files = json.loads(m.read_text())["files"]
bad = [f for f, h in files.items() if not (ROOT / f).is_file() or sha(ROOT / f) != h]
print(f"{len(files)} files checked, {len(bad)} wrong or missing", *bad[:10])
sys.exit(bool(bad))
