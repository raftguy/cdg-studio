#!/usr/bin/env python3
"""
Keep the copies of the burn helper in step with their sources.

The Burn CD+G helper has to work on its own (the editor offers it as a download), so its
files are copied into other places rather than shared:

  mp3g2toc.py                    -> the disc builder inside "Burn CD+G/Burn CD+G.command"
  "Burn CD+G/Burn CD+G.command"  -> <script id="burnsh"> in index.html
  "Burn CD+G/READ ME.txt"        -> <script id="burnreadme"> in index.html

Edit the sources, then run:
    python3 tools/sync_burn.py           # update the copies
    python3 tools/sync_burn.py --check   # only report copies that are out of date (for tests)

To embed another helper file in index.html, add a line to BLOCKS.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDER = "mp3g2toc.py"
HELPER = "Burn CD+G/Burn CD+G.command"
PAGE = "index.html"

# (source file, id of the <script type="text/plain"> block in index.html that holds a copy)
BLOCKS = [
    (HELPER, "burnsh"),
    ("Burn CD+G/READ ME.txt", "burnreadme"),
]

# The disc builder sits in the helper as a quoted heredoc: everything between this line and "PY".
HEREDOC_START = re.compile(r"^python3 - .*<<'PY'.*$", re.M)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as f:
        return f.read()


def write(rel, text):
    with open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="") as f:
        f.write(text)


def with_builder(helper, builder):
    m = HEREDOC_START.search(helper)
    if not m:
        sys.exit(f"{HELPER}: can't find the line that starts the disc builder (python3 - ... <<'PY')")
    end = helper.find("\nPY\n", m.end())
    if end < 0:
        sys.exit(f"{HELPER}: can't find the PY line that ends the disc builder")
    if "\nPY\n" in "\n" + builder:
        sys.exit(f"{BUILDER} can't contain a line that is just PY (it ends the heredoc)")
    if not builder.endswith("\n"):
        builder += "\n"
    return helper[:m.end() + 1] + builder + helper[end + 1:]


def with_block(page, block_id, content):
    if "</script" in content.lower():
        sys.exit(f"The file for #{block_id} can't contain </script")
    content = content.replace("\r\n", "\n")  # index.html keeps Unix line endings
    pat = re.compile(r'(<script type="text/plain" id="%s">\n)(.*?)(</script>)' % re.escape(block_id), re.S)
    m = pat.search(page)
    if not m:
        sys.exit(f'{PAGE}: can\'t find <script type="text/plain" id="{block_id}">')
    if not content.endswith("\n"):
        content += "\n"
    return page[:m.start(2)] + content + page[m.end(2):]


def synced():
    """{file: text as it should be} for every file that holds a copy."""
    helper = with_builder(read(HELPER), read(BUILDER))
    page = read(PAGE)
    for src, block_id in BLOCKS:
        page = with_block(page, block_id, helper if src == HELPER else read(src))
    return {HELPER: helper, PAGE: page}


def stale():
    return [rel for rel, text in synced().items() if read(rel) != text]


def main(argv):
    if argv == ["--check"]:
        out = stale()
        for rel in out:
            print(f"{rel} is out of date. Run: python3 tools/sync_burn.py")
        return 1 if out else 0
    if argv:
        print(__doc__.strip())
        return 1
    for rel, text in synced().items():
        if read(rel) != text:
            write(rel, text)
            print(f"Updated {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
