"""Load exactly one contact sequence from a folder. Never merge sequences."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from touchguard.rct import (
    ARCHIVE_TAC_RE,
    DEPTH_FILE_RE,
    FRAME_FILE_RE,
    IMAGE_SUFFIXES,
    MATERIAL_DIR_RE,
    POSITION_DIR_RE,
    SENSOR_DIR_RE,
    lookup_category,
    load_categories,
)

SEQUENCE_ID_RE = re.compile(r"^(\d{1,7})__p(\d{1,2})__s(\d{1,2})$")
NUMERIC_STEM_RE = re.compile(r"^(\d+)$")
MIN_SIDE = 3

REASON_EMPTY = "empty_input"
REASON_MULTI = "multi_sequence"
REASON_ORDER = "ambiguous_ordering"
REASON_FORMAT = "unsupported_format"
REASON_UNREADABLE = "unreadable_frames"
REASON_DIMENSION = "invalid_dimensions"
REASON_INSUFFICIENT = "insufficient_frames"


def sha256_file(path: Path, chunk: int = 1 << 16) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


@dataclass
class FrameSpec:
    path: Path
    relative_image_path: str
    frame_index: int
    filename: str
    sha256: str | None = None
    width: int | None = None
    height: int | None = None
    format: str | None = None
    readable: bool = False
    error: str | None = None


@dataclass
class SequenceLoad:
    ok: bool
    reason_codes: list[str] = field(default_factory=list)
    explanation: str = ""
    frames: list[FrameSpec] = field(default_factory=list)
    sequence_id: str | None = None
    material_id: str | None = None
    position_id: str | None = None
    sensor_id: str | None = None
    layout: str = "UNKNOWN"
    ordering_rule: str = "UNKNOWN"
    input_dir: str = ""
    unresolved: dict[str, str] = field(default_factory=dict)
    n_sequences_found: int = 0


def parse_sequence_id(sequence_id: str) -> tuple[str, str, str] | None:
    match = SEQUENCE_ID_RE.match(sequence_id.strip())
    if not match:
        return None
    return match.group(1), match.group(2), match.group(3)


def _fail(reason: str, explanation: str, **kwargs) -> SequenceLoad:
    return SequenceLoad(ok=False, reason_codes=[reason], explanation=explanation, **kwargs)


def _image_files(folder: Path) -> list[Path]:
    return sorted(
        p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES
    )


def _contact_frames_dirs(root: Path) -> list[Path]:
    found: list[Path] = []
    if not root.is_dir():
        return found
    for path in root.rglob("*"):
        if not path.is_dir():
            continue
        if path.name == "contact_frames":
            found.append(path)
            continue
        if path.name.startswith("sensor_") and (path / "contact_frames").is_dir():
            continue
        images = [p for p in path.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES]
        if images and any(DEPTH_FILE_RE.match(p.name) or FRAME_FILE_RE.match(p.name) for p in images):
            if path.name != "contact_frames" and not any(
                (path / sub).is_dir() for sub in ("tactile_data", "materials")
            ):
                found.append(path)
    # Deduplicate while preserving a stable order.
    uniq: list[Path] = []
    seen: set[Path] = set()
    for item in sorted(found, key=lambda p: p.as_posix().lower()):
        resolved = item.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        uniq.append(item)
    return uniq


def resolve_rct_sequence_dir(root: Path, sequence_id: str) -> Path | None:
    parsed = parse_sequence_id(sequence_id)
    if parsed is None:
        return None
    mid, pos, sens = parsed
    mid_forms = []
    for form in (mid, mid.zfill(7), mid.lstrip("0") or "0"):
        if form not in mid_forms:
            mid_forms.append(form)
    candidates: list[Path] = []
    for form in mid_forms:
        rel = Path("materials") / f"material_{form}" / "tactile_data" / f"position_{pos}" / f"sensor_{sens}" / "contact_frames"
        candidates.append(root / rel)
        candidates.append(root / f"material_{form}" / "tactile_data" / f"position_{pos}" / f"sensor_{sens}" / "contact_frames")
    for cand in candidates:
        if cand.is_dir():
            return cand
    return None


def _ids_from_path(folder: Path) -> tuple[str | None, str | None, str | None, str | None]:
    posix = folder.resolve().as_posix()
    archive = ARCHIVE_TAC_RE.search(posix)
    if archive:
        mid, pos, sens = archive.group(1), archive.group(2), archive.group(3)
        return f"{mid}__p{pos}__s{sens}", mid, pos, sens
    parts = list(folder.resolve().parts)
    material_id = position_id = sensor_id = None
    for part in parts:
        m = MATERIAL_DIR_RE.match(part)
        if m:
            material_id = m.group(1)
        p = POSITION_DIR_RE.match(part)
        if p:
            position_id = p.group(1)
        s = SENSOR_DIR_RE.match(part)
        if s:
            sensor_id = s.group(1)
    if material_id and position_id and sensor_id:
        return f"{material_id}__p{position_id}__s{sensor_id}", material_id, position_id, sensor_id
    return None, material_id, position_id, sensor_id


def _order_images(files: list[Path]) -> tuple[list[Path], str] | tuple[None, str]:
    if not files:
        return None, REASON_EMPTY
    depth_ok = all(DEPTH_FILE_RE.match(p.name) for p in files)
    frame_ok = all(FRAME_FILE_RE.match(p.name) for p in files)
    numeric_ok = all(NUMERIC_STEM_RE.match(p.stem) for p in files)
    if depth_ok:
        return sorted(files, key=lambda p: p.name), "depth_filename"
    if frame_ok:
        return sorted(files, key=lambda p: int(FRAME_FILE_RE.match(p.name).group(1))), "frame_index"
    if numeric_ok:
        return sorted(files, key=lambda p: int(p.stem)), "numeric_stem"
    return None, REASON_ORDER


def _inspect_image(path: Path) -> FrameSpec:
    spec = FrameSpec(path=path, relative_image_path=path.name, frame_index=0, filename=path.name)
    spec.sha256 = sha256_file(path)
    try:
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            spec.width, spec.height = im.size
            spec.format = (im.format or path.suffix.lstrip(".")).upper()
            spec.readable = spec.width >= MIN_SIDE and spec.height >= MIN_SIDE
            if not spec.readable:
                spec.error = f"image too small: {spec.width}x{spec.height}"
    except Exception as exc:
        spec.readable = False
        spec.error = str(exc)
    return spec


def load_sequence_folder(
    input_dir: Path,
    *,
    sequence_id: str | None = None,
    min_frames: int = 4,
) -> SequenceLoad:
    folder = Path(input_dir)
    if not folder.is_dir():
        return _fail(REASON_EMPTY, f"Input path is not a directory: {folder}", input_dir=str(folder))

    target: Path | None = None
    n_found = 0
    if sequence_id:
        parsed = parse_sequence_id(sequence_id)
        if parsed is None:
            return _fail(
                "invalid_sequence_id",
                "sequence_id must match digits__pP__sS (for example 0700050__p2__s2).",
                input_dir=str(folder),
            )
        target = resolve_rct_sequence_dir(folder, sequence_id)
        if target is None:
            # Allow the folder itself to already be the contact directory.
            own_id, _, _, _ = _ids_from_path(folder)
            if own_id == sequence_id and _image_files(folder):
                target = folder
            elif (folder / "contact_frames").is_dir() and _ids_from_path(folder / "contact_frames")[0] == sequence_id:
                target = folder / "contact_frames"
            else:
                return _fail(
                    REASON_EMPTY,
                    f"Sequence {sequence_id} was not found under {folder}.",
                    input_dir=str(folder),
                    sequence_id=sequence_id,
                )
        n_found = 1
    else:
        direct = _image_files(folder)
        nested_contact = folder / "contact_frames"
        if direct and not any(p.is_dir() and p.name in {"materials", "tactile_data"} for p in folder.iterdir()):
            extra = _contact_frames_dirs(folder)
            extra = [p for p in extra if p.resolve() != folder.resolve()]
            if extra:
                return _fail(
                    REASON_MULTI,
                    "Folder contains both top-level frames and nested contact sequences. Refusing to merge them.",
                    input_dir=str(folder),
                    n_sequences_found=1 + len(extra),
                )
            target = folder
            n_found = 1
        elif nested_contact.is_dir() and _image_files(nested_contact):
            others = [p for p in _contact_frames_dirs(folder) if p.resolve() != nested_contact.resolve()]
            if others:
                return _fail(
                    REASON_MULTI,
                    f"Input contains {1 + len(others)} contact sequences. Pass --sequence-id or a single contact folder.",
                    input_dir=str(folder),
                    n_sequences_found=1 + len(others),
                )
            target = nested_contact
            n_found = 1
        else:
            found = _contact_frames_dirs(folder)
            n_found = len(found)
            if n_found == 0:
                if direct:
                    target = folder
                    n_found = 1
                else:
                    return _fail(
                        REASON_EMPTY,
                        "No supported image files were found in the input folder.",
                        input_dir=str(folder),
                    )
            elif n_found > 1:
                return _fail(
                    REASON_MULTI,
                    f"Input contains {n_found} contact sequences. Refusing to merge them. Pass a single sequence folder or --sequence-id.",
                    input_dir=str(folder),
                    n_sequences_found=n_found,
                )
            else:
                target = found[0]

    files = _image_files(target)
    ordered, ordering = _order_images(files)
    sid, material_id, position_id, sensor_id = _ids_from_path(target)
    if sequence_id:
        sid = sequence_id
    unresolved = {
        "force_signals": "NOT PROVIDED",
        "expected_frame_count": "NOT PROVIDED",
        "sequence_completeness": "NOT PROVIDED",
        "sensor_identity_verified": "NOT PROVIDED",
    }
    if ordered is None:
        return SequenceLoad(
            ok=False,
            reason_codes=[ordering],
            explanation=(
                "Image names do not share one unambiguous ordering rule "
                "(depth_*, frame_*, or numeric stems). Refusing to guess."
            ),
            sequence_id=sid,
            material_id=material_id,
            position_id=position_id,
            sensor_id=sensor_id,
            layout="rct_contact_frames" if sid else "arbitrary_folder",
            ordering_rule="UNKNOWN",
            input_dir=str(target),
            unresolved=unresolved,
            n_sequences_found=n_found,
        )

    frames: list[FrameSpec] = []
    for idx, path in enumerate(ordered):
        spec = _inspect_image(path)
        spec.frame_index = idx
        spec.relative_image_path = path.name
        frames.append(spec)

    unreadable = [f for f in frames if not f.readable]
    small = [f for f in frames if f.width is not None and (f.width < MIN_SIDE or f.height < MIN_SIDE)]

    if not frames:
        return _fail(REASON_EMPTY, "No supported image files were found.", input_dir=str(target), n_sequences_found=n_found)

    if len(frames) < min_frames:
        return SequenceLoad(
            ok=False,
            reason_codes=[REASON_INSUFFICIENT],
            explanation=f"Found {len(frames)} frames; the frozen experiment requires at least {min_frames}.",
            frames=frames,
            sequence_id=sid,
            material_id=material_id,
            position_id=position_id,
            sensor_id=sensor_id,
            layout="rct_contact_frames" if sid else "arbitrary_folder",
            ordering_rule=ordering,
            input_dir=str(target),
            unresolved=unresolved,
            n_sequences_found=n_found,
        )

    if unreadable:
        # Entirely unreadable or mixed: caller maps all-unreadable to INPUT_ERROR.
        reason = REASON_UNREADABLE if not small else REASON_DIMENSION
        if all(not f.readable for f in frames):
            return SequenceLoad(
                ok=False,
                reason_codes=[reason],
                explanation="No readable frames: unreadable files or unsupported dimensions/formats.",
                frames=frames,
                sequence_id=sid,
                material_id=material_id,
                position_id=position_id,
                sensor_id=sensor_id,
                layout="rct_contact_frames" if sid else "arbitrary_folder",
                ordering_rule=ordering,
                input_dir=str(target),
                unresolved=unresolved,
                n_sequences_found=n_found,
            )

    layout = "rct_contact_frames" if sid else "arbitrary_folder"
    return SequenceLoad(
        ok=True,
        frames=frames,
        sequence_id=sid,
        material_id=material_id,
        position_id=position_id,
        sensor_id=sensor_id,
        layout=layout,
        ordering_rule=ordering,
        input_dir=str(target.resolve()),
        unresolved=unresolved,
        n_sequences_found=n_found,
    )


def retrospective_category(material_id: str | None, categories_path: Path | None) -> str | None:
    if not material_id or categories_path is None:
        return None
    catalog = load_categories(Path(categories_path))
    return lookup_category(str(material_id), catalog)
