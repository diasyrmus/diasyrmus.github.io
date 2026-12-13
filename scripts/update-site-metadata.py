#!/usr/bin/env python3
"""Regenerate the published / unpublished note lists in content/site metadata/.

Uses the same rules as the site build (quartz.config.ts):
  - notes with no front matter are not published
  - notes with `draft: true` are not published
  - folders in ignorePatterns (private, templates, .obsidian) are never built

Run from the repository root:  python3 scripts/update-site-metadata.py
"""
import datetime
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
META_DIR_NAME = "site metadata"
META = CONTENT / META_DIR_NAME
IGNORED = {"private", "templates", ".obsidian"}

FM_RE = re.compile(r"^---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|$)", re.S)
DRAFT_RE = re.compile(r"""^draft\s*:\s*["']?true["']?\s*$""", re.M | re.I)


def classify(path):
    text = path.read_text(encoding="utf-8", errors="replace").lstrip("﻿").lstrip()
    if not text.startswith("---"):
        return "no front matter"
    m = FM_RE.match(text)
    if m and DRAFT_RE.search(m.group(1)):
        return "draft"
    return None  # published


def link(rel):
    target = rel.with_suffix("").as_posix()
    name = rel.stem
    return f"[[{target}|{name}]]" if target != name else f"[[{name}]]"


published, unpublished, ignored = {}, {}, {}
for p in sorted(CONTENT.rglob("*.md"), key=lambda p: p.as_posix().lower()):
    rel = p.relative_to(CONTENT)
    top = rel.parts[0] if len(rel.parts) > 1 else ""
    if top == META_DIR_NAME:
        continue
    if top in IGNORED:
        ignored[top] = ignored.get(top, 0) + 1
        continue
    group = top or "Top level"
    reason = classify(p)
    if reason:
        unpublished.setdefault(group, []).append(f"- {link(rel)} — {reason}")
    else:
        published.setdefault(group, []).append(f"- {link(rel)}")


def write(name, title, intro, groups, extra=""):
    total = sum(len(v) for v in groups.values())
    today = datetime.date.today().isoformat()
    out = [
        "---",
        f"title: {title}",
        f"date: {today}",
        "tags:",
        "  - meta",
        'draft: "true"',
        "---",
        "",
        f"{intro} {total} notes, as of {today}.",
        "",
        "Regenerate with `python3 scripts/update-site-metadata.py` from the site folder.",
        "",
    ]
    order = sorted(groups, key=lambda g: (g != "Top level", g.lower()))
    for g in order:
        out += [f"## {g} ({len(groups[g])})", "", *groups[g], ""]
    if extra:
        out += [extra, ""]
    (META / name).write_text("\n".join(out), encoding="utf-8")
    return total


META.mkdir(exist_ok=True)
ign = ", ".join(f"`{k}/` ({v})" for k, v in sorted(ignored.items()))
n_pub = write(
    "Published notes.md",
    "Published notes",
    "Notes that appear on diasyrmus.github.io:",
    published,
)
n_unpub = write(
    "Unpublished notes.md",
    "Unpublished notes",
    "Notes kept off the site, either marked `draft: true` or with no front matter:",
    unpublished,
    extra=(f"## Never built\n\nFolders the site ignores completely (not listed note by note): {ign}."
           if ign else ""),
)
print(f"published: {n_pub}  unpublished: {n_unpub}  ignored: {ignored}")
