"""Build the GitHub catalog and offline prompt browser. Python 3.9+."""
from pathlib import Path
from html import escape
import re

root = Path(__file__).resolve().parents[1]
catalog, sections, options = [], [], []
total = 0
for path in sorted((root / "prompts").glob("*.md")):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", path.stem):
        raise ValueError(f"Invalid filename: {path}")
    source = path.read_text(encoding="utf-8-sig").strip()
    lines = source.splitlines()
    if not lines or not lines[0].startswith("# "):
        raise ValueError(f"Missing category: {path}")
    title = lines[0][2:].strip()
    count = 0
    group = None
    seen = set()
    parts = re.split(r"^(`{3}text\n[\s\S]*?\n`{3})[ \t]*$", source, flags=re.M)
    for i in range(1, len(parts), 2):
        head = parts[i-1].strip().splitlines()
        if not head or not head[-1].startswith("### "):
            raise ValueError(f"Missing prompt heading in {path}")
        for line in head:
            if line.startswith("## "):
                group = line[3:].strip()
        name = head[-1][4:].strip()
        body = parts[i][8:-4].strip()
        if not all((title, group, name, body)) or (group, name) in seen:
            raise ValueError(f"Empty or duplicate entry: {path} / {name}")
        seen.add((group, name))
        label = escape(f"{title} / {group}")
        if label not in options:
            options.append(label)
        sections.append(f'<article><button>复制</button><small>{label}</small><h3>{escape(name)}</h3><p>{escape(body)}</p></article>')
        count += 1
    if not count or source.count("```") != count*2 or sum(len(re.findall(r"^### ", s, re.M)) for s in parts[::2]) != count:
        raise ValueError(f"Check headings and code fences in {path}")
    catalog.append(f"- [{title}](prompts/{path.name}) · {count} 条")
    total += count
if not total:
    raise ValueError("No prompts")
readme = root / "README.md"
before, tail = readme.read_text(encoding="utf-8").split("<!-- catalog -->")
_, after = tail.split("<!-- /catalog -->")
def write(path, value):
    path.write_bytes(value.encode("utf-8"))
write(readme, before + "<!-- catalog -->\n" + "\n".join(catalog) + "\n<!-- /catalog -->" + after)
html = (root / "tools/template.html").read_text(encoding="utf-8")
write(root / "index.html", html.replace("{{options}}", "".join(f"<option>{o}</option>" for o in options)).replace("{{cards}}", "\n".join(sections)))
print(f"{len(catalog)} categories, {total} prompts")
