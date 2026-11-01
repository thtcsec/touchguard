from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Iterable

DEMO_SPARSE_PATHS = [
    "docs/static/data/material_0701420",
    "docs/index.html",
    "docs/README.md",
]
RCT_GIT = "https://github.com/faerber-lab/RCT.git"
FIGSHARE_SHARE_URL = "https://figshare.com/s/a5ed417ba6602ccad0f6"
FIGSHARE_ZIP_URL = "https://figshare.com/ndownloader/files/65037834"
FIGSHARE_FILE_ID = "65037834"
FIGSHARE_PUBLISHED_MD5 = "96ea9966d9e203fd8f1acbbf029985f6"
FIGSHARE_REPORTED_SIZE_GB = 9.23
DATA_RE = re.compile(r"var DATA = (\{.*?\});", re.S)
CONTACT_MEMBER_RE = re.compile(
    r"(^|/)material_\d+/tactile_data/position_\d+/sensor_\d+/(contact_frames/)?(depth_|frame_)",
    re.I,
)
CATALOG_NAME = "material_categories.json"
PROVENANCE_FILENAME = "touchguard_extract_provenance.json"
FORCE_MEMBER_RE = re.compile(r"(^|/)force_data/.+\.txt$", re.I)
CSV_MEMBER_RE = re.compile(r"\.csv$", re.I)


def download_demo(out_dir: Path) -> dict:
    """Clone the public GitHub demo material only (~few MB). Does not fetch Figshare."""
    out_dir = out_dir.resolve()
    repo_dir = out_dir / "rct_github"
    dest = out_dir / "material_0701420"
    out_dir.mkdir(parents=True, exist_ok=True)

    if not (repo_dir / ".git").exists():
        subprocess.run(
            [
                "git",
                "clone",
                "--depth",
                "1",
                "--filter=blob:none",
                "--sparse",
                RCT_GIT,
                str(repo_dir),
            ],
            check=True,
        )
    subprocess.run(
        ["git", "-C", str(repo_dir), "sparse-checkout", "init", "--no-cone"],
        check=False,
    )
    subprocess.run(
        [
            "git",
            "-C",
            str(repo_dir),
            "sparse-checkout",
            "set",
            "--skip-checks",
            *DEMO_SPARSE_PATHS,
        ],
        check=True,
    )
    subprocess.run(["git", "-C", str(repo_dir), "checkout"], check=False)

    src = repo_dir / "docs" / "static" / "data" / "material_0701420"
    if not src.is_dir():
        raise FileNotFoundError(f"Demo material missing after sparse clone: {src}")

    if dest.exists():
        # Keep a stable working copy separate from the git checkout.
        pass
    _copytree(src, dest)

    html_path = repo_dir / "docs" / "index.html"
    html = html_path.read_text(encoding="utf-8", errors="replace")
    match = DATA_RE.search(html)
    if not match:
        raise RuntimeError("Could not extract var DATA from RCT docs/index.html")
    data = json.loads(match.group(1))
    sidecar = {
        "material_id": "0701420",
        "source": "https://github.com/faerber-lab/RCT/blob/main/docs/index.html",
        "note": (
            "z/f arrays are the project-page readout of force_data/position_P_sensor_S.txt "
            "aligned shallow->deep with frame_NN.webp. Original .txt files are not in the "
            "public GitHub demo."
        ),
        "presses": data,
    }
    sidecar_path = out_dir / "force_depth.json"
    sidecar_path.write_text(json.dumps(sidecar, indent=2), encoding="utf-8")
    return {
        "demo_root": str(out_dir),
        "material_dir": str(dest),
        "force_sidecar": str(sidecar_path),
        "git_repo": str(repo_dir),
        "n_presses": sum(len(sensors) for sensors in data.values()),
    }


def figshare_download_command(dest_zip: Path) -> str:
    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    return (
        f"# Obtain rct_dataset.zip from the RCT Figshare item linked on "
        f"https://faerber-lab.github.io/RCT/ (item page {FIGSHARE_SHARE_URL}).\n"
        f"# File id {FIGSHARE_FILE_ID}; Figshare-reported size {FIGSHARE_REPORTED_SIZE_GB} GB; "
        f"published MD5 {FIGSHARE_PUBLISHED_MD5}.\n"
        f"# Suggested local path: {dest_zip}\n"
        "# Non-browser GET to ndownloader has been WAF-blocked (HTTP 202/403). "
        "Download from the item page in a browser, then verify the published MD5. "
        "Do not invent a replacement URL."
    )


def disk_free_bytes(path: Path) -> int:
    path.mkdir(parents=True, exist_ok=True)
    return int(shutil.disk_usage(path).free)


def md5_file(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        while True:
            block = handle.read(chunk)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def verify_archive(zip_path: Path, published_md5: str | None = FIGSHARE_PUBLISHED_MD5) -> dict[str, Any]:
    """Checksum a local zip. Never claims publisher verification without a match."""
    zip_path = zip_path.resolve()
    if not zip_path.is_file():
        return {
            "status": "BLOCKED",
            "reason": f"Archive not found: {zip_path}",
            "path": str(zip_path),
        }
    size = zip_path.stat().st_size
    local_md5 = md5_file(zip_path)
    published = (published_md5 or "").strip().lower() or None
    if published is None:
        status = "LOCAL_CHECKSUM_ONLY"
        matched = None
        reason = "No published checksum was supplied; local MD5 is recorded without publisher verification."
    elif local_md5.lower() == published:
        status = "OK"
        matched = True
        reason = "Local MD5 matches the Figshare-published MD5."
    else:
        status = "BLOCKED"
        matched = False
        reason = "Local MD5 does not match the Figshare-published MD5; refusing to extract."
    return {
        "status": status,
        "path": str(zip_path),
        "size_bytes": size,
        "size_gib": round(size / (1024**3), 4),
        "local_md5": local_md5,
        "published_md5": published,
        "published_md5_matched": matched,
        "reason": reason,
        "figshare_url": FIGSHARE_ZIP_URL,
        "figshare_share": FIGSHARE_SHARE_URL,
        "figshare_file_id": FIGSHARE_FILE_ID,
    }


def _safe_zip_name(name: str) -> bool:
    path = Path(name.replace("\\", "/"))
    return not path.is_absolute() and ".." not in path.parts and name not in ("", "/")


def inspect_zip(zip_path: Path, sample_limit: int = 40) -> dict[str, Any]:
    """List zip entries and metadata without extracting file payloads."""
    zip_path = zip_path.resolve()
    if not zipfile.is_zipfile(zip_path):
        return {"status": "BLOCKED", "reason": f"Not a zip file: {zip_path}", "path": str(zip_path)}
    with zipfile.ZipFile(zip_path) as archive:
        infos = archive.infolist()
        names = [info.filename.replace("\\", "/") for info in infos]
        comment = archive.comment.decode("utf-8", errors="replace") if archive.comment else ""
        catalogs = [n for n in names if Path(n).name.lower() == CATALOG_NAME]
        contact = [n for n in names if CONTACT_MEMBER_RE.search(n) and not n.endswith("/")]
        force = [n for n in names if FORCE_MEMBER_RE.search(n)]
        csvs = [n for n in names if CSV_MEMBER_RE.search(n)]
        materials = sorted(
            {m.group(0) for n in names for m in [re.search(r"material_\d+", n, re.I)] if m}
        )
        sensors = sorted({m.group(1) for n in names for m in [re.search(r"sensor_(\d+)", n, re.I)] if m})
        positions = sorted({m.group(1) for n in names for m in [re.search(r"position_(\d+)", n, re.I)] if m})
        suffixes: dict[str, int] = {}
        for name in names:
            if name.endswith("/"):
                continue
            suffixes[Path(name).suffix.lower() or "<none>"] = suffixes.get(Path(name).suffix.lower() or "<none>", 0) + 1
        return {
            "status": "OK",
            "path": str(zip_path),
            "n_entries": len(infos),
            "comment": comment,
            "catalog_members": catalogs,
            "n_contact_image_members": len(contact),
            "n_force_txt_members": len(force),
            "csv_members": csvs,
            "material_dir_ids": materials,
            "n_material_dirs": len(materials),
            "sensor_ids_in_paths": sensors,
            "position_ids_in_paths": positions,
            "suffix_counts": dict(sorted(suffixes.items())),
            "sample_contact_members": contact[:sample_limit],
            "sample_force_members": force[: min(3, len(force))],
            "sample_entries": names[:sample_limit],
        }


def _wanted_zip_members(names: Iterable[str]) -> list[str]:
    wanted = []
    for name in names:
        if not _safe_zip_name(name):
            continue
        normalized = name.replace("\\", "/")
        if normalized.endswith("/"):
            continue
        base = Path(normalized).name.lower()
        if base == CATALOG_NAME:
            wanted.append(name)
            continue
        if CONTACT_MEMBER_RE.search(normalized):
            wanted.append(name)
            continue
        if FORCE_MEMBER_RE.search(normalized):
            # One sample per later schema note is enough; keep all txt because they are small.
            wanted.append(name)
    return wanted


def extract_experiment_subset(zip_path: Path, dest_dir: Path, listing: dict[str, Any] | None = None) -> dict[str, Any]:
    """Extract catalog, contact frames, and force txt. Skip vision/rest/video payloads."""
    dest_dir = dest_dir.resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)
    listing = listing or inspect_zip(zip_path)
    if listing.get("status") != "OK":
        return {"status": "BLOCKED", "reason": listing.get("reason"), "listing": listing}
    if not listing.get("catalog_members"):
        return {
            "status": "BLOCKED",
            "reason": "material_categories.json is not in the zip; category labels cannot be used.",
            "listing": listing,
        }
    extracted = []
    skipped_unsafe = []
    with zipfile.ZipFile(zip_path) as archive:
        names = [info.filename for info in archive.infolist()]
        wanted = _wanted_zip_members(names)
        for name in wanted:
            if not _safe_zip_name(name):
                skipped_unsafe.append(name)
                continue
            archive.extract(name, dest_dir)
            extracted.append(name.replace("\\", "/"))
    catalogs = [dest_dir / Path(n) for n in listing["catalog_members"]]
    catalog_path = next((p for p in catalogs if p.is_file()), None)
    return {
        "status": "OK",
        "dest": str(dest_dir),
        "n_extracted": len(extracted),
        "extracted_members": extracted,
        "n_skipped_unsafe": len(skipped_unsafe),
        "catalog_path": str(catalog_path) if catalog_path else None,
        "extracted_catalogs": [n for n in extracted if Path(n).name.lower() == CATALOG_NAME],
        "n_extracted_contact": sum(1 for n in extracted if CONTACT_MEMBER_RE.search(n)),
        "n_extracted_force": sum(1 for n in extracted if FORCE_MEMBER_RE.search(n)),
    }


def provenance_path(extract_dir: Path) -> Path:
    return extract_dir.resolve() / PROVENANCE_FILENAME


def build_extracted_file_manifest(dest_dir: Path, relative_names: Iterable[str]) -> dict[str, Any]:
    dest_dir = dest_dir.resolve()
    files: list[dict[str, Any]] = []
    missing: list[str] = []
    for name in relative_names:
        rel = str(name).replace("\\", "/")
        path = dest_dir / rel
        if not path.is_file():
            missing.append(rel)
            continue
        files.append(
            {
                "relative_path": rel,
                "size_bytes": int(path.stat().st_size),
                "md5": md5_file(path),
            }
        )
    return {"files": files, "missing": missing}


def write_extract_provenance(
    dest_dir: Path,
    verify: dict[str, Any],
    extract: dict[str, Any],
    files: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Record that dest_dir came from a successfully verified archive. Catalog-only is not enough."""
    dest_dir = dest_dir.resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)
    members = extract.get("extracted_members") or []
    if files is None:
        built = build_extracted_file_manifest(dest_dir, members)
        files = built["files"]
        missing = built["missing"]
    else:
        missing = []
    catalog_listed = any(Path(str(row.get("relative_path", ""))).name.lower() == CATALOG_NAME for row in files)
    verified = verify.get("status") == "OK" and verify.get("published_md5_matched") is True
    if not verified:
        return {
            "status": "BLOCKED",
            "official": False,
            "reason": "Refusing to record official provenance for an unverified archive.",
            "archive": {
                "path": verify.get("path"),
                "local_md5": verify.get("local_md5"),
                "published_md5": verify.get("published_md5"),
                "published_md5_matched": verify.get("published_md5_matched"),
                "verify_status": verify.get("status"),
            },
        }
    if missing or not files or not catalog_listed:
        return {
            "status": "BLOCKED",
            "official": False,
            "reason": (
                "Refusing to record official provenance: extracted files are missing or "
                "the catalog is not in the file manifest."
            ),
            "missing": missing,
        }
    payload = {
        "status": "OK",
        "official": True,
        "source": "official_verified_archive",
        "archive": {
            "path": verify.get("path"),
            "size_bytes": verify.get("size_bytes"),
            "local_md5": verify.get("local_md5"),
            "published_md5": verify.get("published_md5"),
            "published_md5_matched": verify.get("published_md5_matched"),
            "verify_status": verify.get("status"),
            "figshare_url": verify.get("figshare_url"),
            "figshare_file_id": verify.get("figshare_file_id"),
        },
        "catalog_path": extract.get("catalog_path"),
        "files": files,
        "n_files": len(files),
        "reason": "Extracted files are tied to a successfully verified archive.",
    }
    path = provenance_path(dest_dir)
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    payload["provenance_path"] = str(path)
    return payload


def validate_extract_reuse(
    extract_dir: Path,
    verify: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Reuse extracted data only with a verified-archive file manifest. Catalog alone is insufficient."""
    extract_dir = extract_dir.resolve()
    catalogs = list(extract_dir.rglob(CATALOG_NAME)) if extract_dir.exists() else []
    if verify is not None and verify.get("status") != "OK":
        return {
            "status": "BLOCKED",
            "official": False,
            "catalog_present": bool(catalogs),
            "reason": verify.get("reason") or "Supplied archive failed verification.",
        }
    path = provenance_path(extract_dir)
    if not path.is_file():
        return {
            "status": "BLOCKED",
            "official": False,
            "catalog_present": bool(catalogs),
            "reason": (
                "Extracted data cannot be reused: no provenance manifest tying the required "
                "files to a successfully verified archive. Presence of material_categories.json "
                "alone is not sufficient. Do not treat this tree as official RCT data."
            ),
        }
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {
            "status": "BLOCKED",
            "official": False,
            "catalog_present": bool(catalogs),
            "reason": f"Provenance manifest could not be read: {exc}",
        }
    archive = payload.get("archive") or {}
    files = payload.get("files") or []
    catalog_listed = any(Path(str(row.get("relative_path", ""))).name.lower() == CATALOG_NAME for row in files)
    recorded_ok = (
        payload.get("status") == "OK"
        and payload.get("official") is True
        and archive.get("verify_status") == "OK"
        and archive.get("published_md5_matched") is True
        and bool(files)
        and catalog_listed
    )
    if not recorded_ok:
        return {
            "status": "BLOCKED",
            "official": False,
            "catalog_present": bool(catalogs),
            "provenance_path": str(path),
            "reason": (
                "Recorded provenance is not from a successfully verified archive, or it does "
                "not list the required extracted files including material_categories.json. "
                "Do not treat this tree as official RCT data."
            ),
        }
    missing: list[str] = []
    mismatched: list[str] = []
    for entry in files:
        rel = str(entry.get("relative_path", "")).replace("\\", "/")
        file_path = extract_dir / rel
        if not rel or not file_path.is_file():
            missing.append(rel or "<missing-path>")
            continue
        if entry.get("size_bytes") is not None and int(file_path.stat().st_size) != int(entry["size_bytes"]):
            mismatched.append(rel)
            continue
        expected_md5 = entry.get("md5")
        if expected_md5 and md5_file(file_path) != expected_md5:
            mismatched.append(rel)
    if missing or mismatched:
        return {
            "status": "BLOCKED",
            "official": False,
            "catalog_present": bool(catalogs),
            "provenance_path": str(path),
            "missing": missing,
            "mismatched": mismatched,
            "reason": (
                "Extracted files do not match the recorded provenance manifest. "
                "Do not treat this tree as official RCT data."
            ),
        }
    if verify is not None and verify.get("local_md5") != archive.get("local_md5"):
        return {
            "status": "BLOCKED",
            "official": False,
            "catalog_present": bool(catalogs),
            "provenance_path": str(path),
            "reason": "Supplied archive MD5 does not match the provenance record.",
        }
    return {
        "status": "OK",
        "official": True,
        "catalog_present": True,
        "provenance_path": str(path),
        "n_files": len(files),
        "archive": archive,
        "reason": "Reused extracted files match provenance from a successfully verified archive.",
    }


def _copytree(src: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for path in src.rglob("*"):
        rel = path.relative_to(src)
        target = dest / rel
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())


def fetch_url(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "TouchGuard/0.1"})
    with urllib.request.urlopen(req, timeout=60) as resp, dest.open("wb") as f:
        f.write(resp.read())
