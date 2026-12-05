"""Build the three supplied late-season write-ups and add them to trails.json."""

from pathlib import Path
import json
import re
from build_trail_reports import build_report, load_fonts


ROOT = Path(__file__).resolve().parents[1]
SEASONS = [
    {
        "source": ROOT / "content/season-14-hallowed-peak-2025.md",
        "id": "2025-autumn",
        "year": 2025,
        "season": "Autumn",
        "title": "Hallowed Peak",
        "pdf": "pdfs/2025/Hallowed Peak 2025 Write Up.pdf",
    },
    {
        "source": ROOT / "content/season-15-wintermas-2025.md",
        "id": "2025-winter",
        "year": 2025,
        "season": "Winter",
        "title": "Wintermas",
        "pdf": "pdfs/2025/Wintermas 2025 Write Up.pdf",
    },
    {
        "source": ROOT / "content/season-16-the-great-undoing-2026.md",
        "id": "2026-finale",
        "year": 2026,
        "season": "Finale",
        "title": "The Great Undoing",
        "pdf": "pdfs/2026/The Great Undoing Write Up.pdf",
    },
]


def parse_source(path):
    text = path.read_text(encoding="utf-8")
    matches = list(re.finditer(r"(?m)^## (\d+)\. (.+)$", text))
    entries = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[match.end():end].strip()
        lines = block.splitlines()
        fields = {}
        for line in lines[:3]:
            key, sep, value = line.partition(": ")
            if sep:
                fields[key] = value.strip()
        title = match.group(2).strip()
        secret = title.endswith(" · Secret trail")
        if secret:
            title = title.removesuffix(" · Secret trail")
        recap = " ".join(line.strip() for line in lines[3:] if line.strip())
        if not recap or not fields.get("Main character"):
            raise ValueError(f"Incomplete trail {path.name}: {title}")
        entries.append({
            "number": int(match.group(1)),
            "title": title,
            "main": fields["Main character"],
            "others": [part.strip() for part in fields.get("Other characters", "").split(",") if part.strip()],
            "themes": [part.strip() for part in fields.get("Themes", "").split(",") if part.strip()],
            "recap": recap,
            "secret": secret,
        })
    if [entry["number"] for entry in entries] != list(range(1, len(entries) + 1)):
        raise ValueError(f"Trail numbers are incomplete in {path.name}")
    return entries


def main():
    load_fonts()
    index_path = ROOT / "trails.json"
    existing = json.loads(index_path.read_text(encoding="utf-8"))
    existing_by_id = {item["id"]: item for item in existing}
    prefixes = tuple(f"{season['id']}-" for season in SEASONS)
    original = [item for item in existing if not item["id"].startswith(prefixes)]
    added = []
    for season in SEASONS:
        entries = parse_source(season["source"])
        start = len(added)
        for entry in entries:
            trail_id = f"{season['id']}-{entry['number']}"
            previous = existing_by_id.get(trail_id, {})
            summary = entry["recap"][:205].rsplit(" ", 1)[0].rstrip(" ,;:-")
            if len(entry["recap"]) > 205:
                summary += "…"
            added.append({
                "id": trail_id,
                "year": season["year"],
                "season": season["season"],
                "seasonTitle": season["title"],
                "number": entry["number"],
                "title": entry["title"],
                "summary": summary,
                "mainCharacter": entry["main"],
                "otherCharacters": entry["others"],
                "themes": entry["themes"],
                "searchText": entry["recap"],
                "pdf": season["pdf"],
                "image": previous.get("image"),
                "secret": entry["secret"],
                **({"aliases": previous["aliases"]} if "aliases" in previous else {}),
            })
        destination = ROOT / season["pdf"]
        build_report(season["id"], added[start:], destination)
        print(f"{season['title']} {season['year']}: {len(entries)} trails, {destination}")
    index_path.write_text(json.dumps(original + added, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Indexed {len(original) + len(added)} trails")


if __name__ == "__main__":
    main()
