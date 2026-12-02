"""018.B incremental adaptation: approved 018.A/017.C packaging helpers."""
import hashlib
import json
import runpy
import stat
import zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
P = runpy.run_path(str(ROOT / "scripts/package-replay-017c.py"))
DEST = Path("D:/AI-Dev/audits/018b-20261202")
sha = lambda b: hashlib.sha256(b).hexdigest()
def main():
    before = json.loads((ROOT / "docs/evidence/validation-018b/baseline.json").read_text("utf-8"))
    changed = []
    for e in before["inventory"]:
        p = ROOT / e["path"]
        if not p.is_file() or sha(p.read_bytes()) != e["sha256"]:
            changed.append(e["path"])
    assert all(n in ("docs/development-status.md", "docs/decisions.md", "docs/traceability.md", "docs/academic-rubric.md", "docs/evaluation-protocol.md") for n in changed), changed
    names = sorted(set(changed + ["docs/validation-018b-review.md", "scripts/real-agent-018b.py", "scripts/validation-018b-browser.mjs", "scripts/package-validation-018b.py"] + [p.relative_to(ROOT).as_posix() for p in (ROOT / "docs/evidence/validation-018b").rglob("*") if p.is_file()]))
    secrets = P["known_secrets"]()
    current = {}
    for n in names:
        assert P["allowed"](n) and not Path(n).is_absolute() and ".." not in Path(n).parts and ":" not in n
        current[n] = P["checked_bytes"](ROOT, n, secrets)
    assert len(current) == len({n.casefold() for n in current})
    DEST.mkdir(parents=True, exist_ok=True)
    z = DEST / "btc-trading-agent-review-018b.zip"
    inv = DEST / "btc-trading-agent-review-018b.inventory.json"
    assert not z.exists() and not inv.exists()
    with zipfile.ZipFile(z, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for n,b in current.items(): archive.writestr(n,b)
    records=[]
    # One read per member verifies CRC (ZipFile.read), bytes, sizes, SHA, paths.
    with zipfile.ZipFile(z) as archive:
        assert archive.namelist() == list(current)
        for e in archive.infolist():
            assert not stat.S_ISLNK(e.external_attr >> 16)
            b = archive.read(e.filename)
            assert b == current[e.filename] and len(b) == e.file_size
            records.append({"path":e.filename,"bytes":len(b),"sha256":sha(b),"crc32":f"{e.CRC:08x}"})
    report={"zip":str(z),"bytes":z.stat().st_size,"sha256":sha(z.read_bytes()),"entries":len(records),"files":records,"crc":"OK","paths_sizes_hashes_verified":True,"external_sources_required":before["references"],"baseline_directory":"D:/AI-Dev/audits/018a-20261202","incremental":True,"functional_sources_unchanged":True,"known_secret_values_checked":len(secrets),"exclusions":"Private SQLite and backups, private baseline, secrets, dependencies, caches, logs and Ollama models","secret_scan_limit":"Known values and inherited credential markers; not universal proof"}
    with inv.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
    print(json.dumps({"zip":{"path":str(z),"bytes":z.stat().st_size,"sha256":report["sha256"]},"inventory":{"path":str(inv),"bytes":inv.stat().st_size,"sha256":sha(inv.read_bytes())}},indent=2))
if __name__ == "__main__": main()
