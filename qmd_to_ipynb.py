#!/usr/bin/env python3
"""
qmd_to_ipynb_noclear_stripopts.py

Usage:
    python qmd_to_ipynb_noclear_stripopts.py path/to/file.qmd

Behavior:
- Converts a Quarto .qmd to a Jupyter .ipynb in OUTPUT_DIR
- Executable code blocks -> code cells
- All code cells are cleared EXCEPT those marked to keep via:
    #| tags: [noclear]   OR   #| keep: true
- In kept code cells, ALL lines starting with '#|' are removed
- Markdown text is preserved as markdown cells
"""

import sys
import os
import json
import re

# ===== Hard-coded output directory =====
OUTPUT_DIR = "/Users/admin/gh/hdpy/notebooks/nb"

# --- Helpers -----------------------------------------------------------------

_LANGS_COMMON = {"python", "r", "bash", "sh", "zsh", "julia", "javascript", "js", "typescript", "ts"}

def _is_executable_chunk(langspec: str) -> bool:
    langspec = langspec.strip().lower()
    if langspec.startswith("{") and langspec.endswith("}"):
        return True
    bare = langspec.strip("` ").strip()
    return bare in _LANGS_COMMON

_KEEP_TAG_RE = re.compile(r"^\s*#\|\s*tags\s*:\s*\[([^\]]*)\]", re.IGNORECASE | re.MULTILINE)
_KEEP_FLAG_RE = re.compile(r"^\s*#\|\s*keep\s*:\s*(true|yes|1)\s*$", re.IGNORECASE | re.MULTILINE)

def _has_keep_signal(body: str) -> bool:
    if _KEEP_FLAG_RE.search(body):
        return True
    m = _KEEP_TAG_RE.search(body)
    if m:
        tags_str = m.group(1)
        tags = [t.strip().strip("'\"") for t in tags_str.split(",")]
        return any(t.lower() in {"noclear", "keep"} for t in tags)
    return False

def _strip_quarto_option_lines(lines):
    """Remove all Quarto option lines that start with '#|' (any indentation)."""
    return [ln for ln in lines if not ln.lstrip().startswith("#|")]

# --- Core --------------------------------------------------------------------

FENCE_RE = re.compile(
    r"```([^\n]*)\n"      # opening fence + langspec (group 1)
    r"(.*?)"              # body (group 2), non-greedy
    r"\n```",             # closing fence
    re.DOTALL
)

def qmd_to_ipynb(filepath: str):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    cells = []
    pos = 0

    for m in FENCE_RE.finditer(content):
        start, end = m.span()
        langspec = m.group(1).strip()
        body = m.group(2)

        # Preceding text -> markdown
        if start > pos:
            text_chunk = content[pos:start]
            if text_chunk.strip():
                cells.append({
                    "cell_type": "markdown",
                    "metadata": {},  # no tags/metadata carried over
                    "source": text_chunk.splitlines(keepends=True)
                })

        if _is_executable_chunk(langspec):
            keep_code = _has_keep_signal(body)
            if keep_code:
                raw_lines = body.splitlines(keepends=True)
                code_source = _strip_quarto_option_lines(raw_lines)
            else:
                code_source = []
            cells.append({
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},  # keep empty to avoid ipynb tags
                "outputs": [],
                "source": code_source
            })
        else:
            # Non-exec fence -> markdown (as literal fenced block)
            fence_text = content[start:end]
            cells.append({
                "cell_type": "markdown",
                "metadata": {},
                "source": fence_text.splitlines(keepends=True)
            })

        pos = end

    # Trailing text
    if pos < len(content):
        tail = content[pos:]
        if tail.strip():
            cells.append({
                "cell_type": "markdown",
                "metadata": {},
                "source": tail.splitlines(keepends=True)
            })

    notebook = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"}
        },
        "nbformat": 4,
        "nbformat_minor": 5
    }

    base = os.path.splitext(os.path.basename(filepath))[0]
    out_path = os.path.join(OUTPUT_DIR, base + ".ipynb")

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(notebook, f, indent=2)

    print(f"Notebook saved to {out_path}")

# --- CLI ---------------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python qmd_to_ipynb_noclear_stripopts.py <file.qmd>")
        sys.exit(1)
    qmd_to_ipynb(sys.argv[1])
