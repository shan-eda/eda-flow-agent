"""Validate skill structure and bundle edaflow into a distributable .skill archive."""
from __future__ import annotations

import argparse
import hashlib
import json
import py_compile
import re
import sys
import zipfile
from pathlib import Path

REQUIRED_ROOT_FILES = (
    "SKILL.md",
    "README.md",
    "CHANGELOG.md",
    "THIRD_PARTY_NOTICES.md",
    ".gitignore",
    ".gitattributes",
)
LINK_PATTERN = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]*)?\)")
FRONTMATTER_NAME = re.compile(r"(?m)^name:\s*([a-z0-9-]+)\s*$")
FIXED_ZIP_TIME = (2026, 1, 1, 0, 0, 0)


def parse_skill_name(skill_md: Path) -> str:
    text = skill_md.read_text(encoding="utf-8")
    hit = FRONTMATTER_NAME.search(text)
    if not hit:
        raise ValueError(f"Missing valid 'name:' frontmatter in {skill_md}")
    return hit.group(1)


def collect_bundle_files(skill_dir: Path) -> list[Path]:
    bundle: list[Path] = []
    for rel in REQUIRED_ROOT_FILES:
        candidate = skill_dir / rel
        if not candidate.is_file():
            raise FileNotFoundError(f"Required file missing: {candidate}")
        bundle.append(candidate)

    ref_dir = skill_dir / "references"
    script_dir = skill_dir / "scripts"
    if not ref_dir.is_dir() or not script_dir.is_dir():
        raise FileNotFoundError("Both 'references/' and 'scripts/' directories must exist")

    bundle.extend(sorted(p for p in ref_dir.rglob("*.md") if p.is_file()))
    bundle.extend(sorted(p for p in script_dir.iterdir() if p.is_file() and p.suffix == ".py"))
    return bundle


def verify_bundle(skill_dir: Path, files: list[Path], pending_output: Path | None = None) -> list[str]:
    issues: list[str] = []
    pending_resolved = pending_output.resolve() if pending_output else None
    for item in files:
        if item.suffix == ".py":
            try:
                py_compile.compile(str(item), doraise=True)
            except py_compile.PyCompileError as err:
                issues.append(f"Python syntax error in {item.name}: {err}")
        elif item.suffix == ".md":
            content = item.read_text(encoding="utf-8")
            for raw_link in LINK_PATTERN.findall(content):
                href = raw_link.strip()
                if not href or href.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                resolved = (item.parent / href).resolve()
                if not resolved.exists() and resolved != pending_resolved:
                    issues.append(f"Broken relative link in {item.relative_to(skill_dir)}: {href}")
    return issues


def build_archive(skill_dir: Path, skill_name: str, files: list[Path], out_path: Path) -> dict:
    dest = out_path.resolve()
    if dest in {f.resolve() for f in files}:
        raise ValueError("Archive output path must not overwrite a source file")
    dest.parent.mkdir(parents=True, exist_ok=True)

    staging = dest.with_suffix(dest.suffix + ".staging")
    try:
        with zipfile.ZipFile(staging, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            for src in files:
                arc_name = f"{skill_name}/{src.relative_to(skill_dir).as_posix()}"
                entry = zipfile.ZipInfo(filename=arc_name, date_time=FIXED_ZIP_TIME)
                entry.compress_type = zipfile.ZIP_DEFLATED
                entry.external_attr = 0o644 << 16
                zf.writestr(entry, src.read_bytes())

        with zipfile.ZipFile(staging, mode="r") as zf:
            bad_member = zf.testzip()
            if bad_member is not None:
                raise RuntimeError(f"Archive CRC check failed on {bad_member}")
            expected_entry = f"{skill_name}/SKILL.md"
            if expected_entry not in zf.namelist():
                raise RuntimeError(f"Missing {expected_entry} in built archive")

        staging.replace(dest)
    finally:
        if staging.exists():
            staging.unlink()

    raw_bytes = dest.read_bytes()
    return {
        "skill": skill_name,
        "archive": str(dest),
        "file_count": len(files),
        "size_bytes": len(raw_bytes),
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
    }


def main(argv: list[str] | None = None) -> int:
    skill_dir = Path(__file__).resolve().parent.parent
    skill_name = parse_skill_name(skill_dir / "SKILL.md")

    cli = argparse.ArgumentParser(description="Validate and package this skill into a .skill ZIP file.")
    cli.add_argument(
        "--output",
        type=Path,
        default=skill_dir / "dist" / f"{skill_name}.skill",
        help="Destination path for the generated .skill file",
    )
    cli.add_argument(
        "--check-only",
        action="store_true",
        help="Only validate links, frontmatter, and Python syntax without writing an archive",
    )
    opts = cli.parse_args(argv)

    files = collect_bundle_files(skill_dir)
    issues = verify_bundle(skill_dir, files, pending_output=None if opts.check_only else opts.output)
    if issues:
        print(json.dumps({"ok": False, "issues": issues}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    if opts.check_only:
        print(json.dumps({"ok": True, "skill": skill_name, "checked_files": len(files)}, ensure_ascii=False, indent=2))
        return 0

    summary = build_archive(skill_dir, skill_name, files, opts.output)
    print(json.dumps({"ok": True, **summary}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
