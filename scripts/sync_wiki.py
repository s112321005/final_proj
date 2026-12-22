#!/usr/bin/env python3
"""Compile wiki/ markdown frontmatter into data/wiki.json and lint TripNote Wiki."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIKI_DIR = ROOT / "wiki"
CITIES_DIR = WIKI_DIR / "cities"
SPOTS_DIR = WIKI_DIR / "spots"
IMAGES_DIR = ROOT / "images"
OUTPUT_JSON = ROOT / "data" / "wiki.json"

CITY_ORDER = ["東京", "京都", "大阪", "台北"]
STANDARD_TAGS = {"文化景點", "美食", "自然景觀", "地標夜景", "慢活咖啡"}
EXTENDED_TAGS = {"數位藝術"}
KNOWN_TAGS = STANDARD_TAGS | EXTENDED_TAGS
REQUIRED_SPOT_FIELDS = (
    "id",
    "city",
    "type",
    "title",
    "area",
    "tags",
    "duration",
    "cost",
    "coords",
    "image",
    "description",
    "transport",
)


def is_placeholder_line(line: str) -> bool:
    """過濾掉給 Wiki 維護者看的範例與佔位文字。"""
    stripped = line.strip()
    return (
        "範例格式：" in stripped
        or stripped.startswith("- _範例")
        or stripped == "- _（尚未填入紀錄）_"
        or "(增補)" in stripped
    )


def _strip_inline_comment(value: str) -> str:
    in_single = False
    in_double = False
    for i, ch in enumerate(value):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if i == 0 or value[i - 1].isspace():
                return value[:i].rstrip()
    return value.rstrip()


def _parse_scalar(raw: str):
    val = raw.strip()
    if val == "":
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        if val.startswith('"'):
            try:
                return json.loads(val)
            except json.JSONDecodeError:
                return val[1:-1]
        return val[1:-1]
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(item) for item in inner.split(",")]
    if val.lower() == "true":
        return True
    if val.lower() == "false":
        return False
    if val.lower() in {"null", "~"}:
        return None
    if re.fullmatch(r"-?\d+", val):
        return int(val)
    if re.fullmatch(r"-?\d+\.\d+", val):
        return float(val)
    return val


def parse_frontmatter(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise ValueError(f"{path}: 缺少 YAML frontmatter 起始 ---")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError(f"{path}: 缺少 YAML frontmatter 結尾 ---")
    fm_text, body = parts[1], parts[2]
    data: dict = {}
    lines = fm_text.splitlines()
    i = 0
    while i < len(lines):
        line = _strip_inline_comment(lines[i])
        if not line.strip():
            i += 1
            continue
        if ":" not in line:
            i += 1
            continue
        key, rest = line.split(":", 1)
        key = key.strip()
        rest = rest.strip()
        if rest != "":
            data[key] = _parse_scalar(rest)
            i += 1
            continue
        # Peek indented block (list or dict)
        block_lines = []
        j = i + 1
        while j < len(lines):
            nxt = lines[j]
            if not nxt.strip():
                j += 1
                continue
            if nxt[0].isspace():
                block_lines.append(nxt)
                j += 1
            else:
                break
        if not block_lines:
            data[key] = ""
        elif block_lines[0].lstrip().startswith("- "):
            data[key] = [
                _parse_scalar(_strip_inline_comment(bl.lstrip()[2:]))
                for bl in block_lines
                if bl.lstrip().startswith("- ")
            ]
        else:
            nested = {}
            for bl in block_lines:
                clean = _strip_inline_comment(bl.strip())
                if ":" in clean:
                    nk, nv = clean.split(":", 1)
                    nested[nk.strip()] = _parse_scalar(nv.strip())
            data[key] = nested
        i = j
    return data, body


def load_cities() -> tuple[dict, dict, list[tuple[Path, dict, str]]]:
    city_coords: dict[str, dict[str, float]] = {}
    city_photos: dict[str, str] = {}
    city_docs: list[tuple[Path, dict, str]] = []
    if not CITIES_DIR.exists():
        return city_coords, city_photos, city_docs
    files = sorted(CITIES_DIR.glob("*.md"))
    for fp in files:
        fm, body = parse_frontmatter(fp)
        city_docs.append((fp, fm, body))
        city = fm.get("city")
        if city:
            coords = fm.get("coords")
            if isinstance(coords, dict) and "lat" in coords and "lon" in coords:
                city_coords[city] = {"lat": float(coords["lat"]), "lon": float(coords["lon"])}
            if fm.get("coverPhoto"):
                city_photos[city] = str(fm["coverPhoto"])
    # Preserve CITY_ORDER where possible
    ordered_coords = {c: city_coords[c] for c in CITY_ORDER if c in city_coords}
    ordered_coords.update({c: v for c, v in city_coords.items() if c not in ordered_coords})
    ordered_photos = {c: city_photos[c] for c in CITY_ORDER if c in city_photos}
    ordered_photos.update({c: v for c, v in city_photos.items() if c not in ordered_photos})
    return ordered_coords, ordered_photos, city_docs


def load_spots() -> list[tuple[Path, dict, str]]:
    if not SPOTS_DIR.exists():
        return []
    docs: list[tuple[Path, dict, str]] = []
    for fp in sorted(SPOTS_DIR.rglob("*.md")):
        fm, body = parse_frontmatter(fp)
        docs.append((fp, fm, body))

    def sort_key(item: tuple[Path, dict, str]):
        _, fm, _ = item
        city = str(fm.get("city", ""))
        c_idx = CITY_ORDER.index(city) if city in CITY_ORDER else 999
        return (c_idx, city, str(fm.get("id", "")))

    docs.sort(key=sort_key)
    return docs


def build_spot_record(fm: dict) -> dict:
    rec = {
        "id": fm["id"],
        "city": fm["city"],
        "type": fm["type"],
        "title": fm["title"],
        "area": fm["area"],
        "tags": list(fm["tags"]),
        "duration": int(fm["duration"]),
        "cost": int(fm["cost"]),
        "coords": [float(fm["coords"][0]), float(fm["coords"][1])],
        "image": fm["image"],
        "description": fm["description"],
        "transport": fm["transport"],
    }
    if fm.get("mapUrl"):
        rec["mapUrl"] = str(fm["mapUrl"])
    return rec


def run_lint(
    city_coords: dict,
    city_docs: list[tuple[Path, dict, str]],
    spot_docs: list[tuple[Path, dict, str]],
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    seen_ids: dict[str, Path] = {}
    all_ids = {str(fm.get("id")) for _, fm, _ in spot_docs if fm.get("id")}
    inbound_refs: dict[str, set[str]] = {sid: set() for sid in all_ids}

    for fp, fm, _ in city_docs:
        city = fm.get("city")
        if not city:
            errors.append(f"[CITY] {fp.name}: 缺少 city 欄位")
        coords = fm.get("coords")
        if not (isinstance(coords, dict) and "lat" in coords and "lon" in coords):
            errors.append(f"[CITY] {fp.name}: coords 格式須為 {{lat, lon}}")
        if not fm.get("coverPhoto"):
            warnings.append(f"[CITY] {fp.name}: 缺少 coverPhoto")

    # Collect all valid wikilink targets across wiki/ (spots, cities, rules, packing, routes, comparisons)
    all_targets: set[str] = {str(fm.get("id")) for _, fm, _ in spot_docs if fm.get("id")}
    all_targets |= {str(fm.get("city")) for _, fm, _ in city_docs if fm.get("city")}
    for md_path in sorted(WIKI_DIR.rglob("*.md")):
        if md_path.name in {"index.md", "log.md"}:
            continue
        all_targets.add(md_path.stem)

    # Validate frontmatter for rules/ and packing/ modules
    rules_dir = WIKI_DIR / "rules"
    packing_dir = WIKI_DIR / "packing"
    module_docs: list[Path] = []
    for sub in (rules_dir, packing_dir):
        if sub.exists():
            module_docs.extend(sorted(sub.rglob("*.md")))
    for mp in module_docs:
        rel = mp.relative_to(ROOT)
        try:
            mfm, _ = parse_frontmatter(mp)
        except ValueError as exc:
            errors.append(f"[MODULE] {exc}")
            continue
        required = ("title", "category", "last_updated", "tags")
        if mp.is_relative_to(rules_dir):
            required = required + ("applies_to", "status")
        for field in required:
            if field not in mfm or mfm[field] in ("", None, []):
                errors.append(f"[MODULE] {rel}: 缺少必填欄位 '{field}'")
        if mfm.get("status") == "needs-check":
            warnings.append(f"[RULE] {rel}: status 為 'needs-check'（待查證並匯入官方來源）")

    # Collect wikilinks across all wiki pages (ignoring fenced code blocks and inline code spans)
    wiki_link_re = re.compile(r"\[\[([^\[\]|]+)(?:\|[^\]]+)?\]\]")
    fenced_code_re = re.compile(r"```[\s\S]*?```")
    inline_code_re = re.compile(r"`[^`\n]+`")
    for md_path in sorted(WIKI_DIR.rglob("*.md")):
        if md_path.name in {"index.md", "log.md"}:
            continue
        text = md_path.read_text(encoding="utf-8")
        scan_text = inline_code_re.sub("", fenced_code_re.sub("", text))
        src_name = str(md_path.relative_to(ROOT))
        for raw_target in wiki_link_re.findall(scan_text):
            target = raw_target.strip()
            if target in inbound_refs:
                if md_path.stem != target:
                    inbound_refs[target].add(src_name)
            elif target not in all_targets:
                errors.append(f"[LINK] {src_name}: 壞掉的 wikilink [[{target}]]")

    for fp, fm, _ in spot_docs:
        rel = fp.relative_to(ROOT)
        for field in REQUIRED_SPOT_FIELDS:
            if field not in fm or fm[field] in ("", None, []):
                errors.append(f"[SPOT] {rel}: 缺少必填欄位 '{field}'")
        sid = fm.get("id")
        if sid:
            if sid in seen_ids:
                errors.append(f"[DUP] {rel}: id '{sid}' 與 {seen_ids[sid].relative_to(ROOT)} 重複")
            seen_ids[sid] = fp
            if fp.stem != sid:
                warnings.append(f"[NAME] {rel}: 檔名 '{fp.stem}.md' 與 id '{sid}' 不一致")
        city = fm.get("city")
        if city and city not in city_coords:
            errors.append(f"[CITY] {rel}: 城市 '{city}' 尚未在 wiki/cities/ 建立總覽頁")
        if fm.get("type") not in {"spot", "food"}:
            errors.append(f"[TYPE] {rel}: type 必須為 'spot' 或 'food'（目前：{fm.get('type')}）")
        coords = fm.get("coords")
        if not (
            isinstance(coords, list)
            and len(coords) == 2
            and all(isinstance(v, (int, float)) for v in coords)
        ):
            errors.append(f"[COORDS] {rel}: coords 格式須為 [lat, lon]")
        tags = fm.get("tags") or []
        if isinstance(tags, list):
            for t in tags:
                if t in EXTENDED_TAGS:
                    warnings.append(f"[TAG] {rel}: 使用擴充標籤 '{t}'（前端 #travel-form 尚未內建勾選框）")
                elif t not in STANDARD_TAGS:
                    warnings.append(f"[TAG] {rel}: 未知標籤 '{t}'")
        if fm.get("status") in {"needs-check", "closed"}:
            warnings.append(f"[STATUS] {rel}: status 為 '{fm.get('status')}'")
        if sid and not inbound_refs.get(sid):
            warnings.append(f"[ORPHAN] {rel}: 沒有其他頁面以 [[{sid}]] 連結到此頁")
        if sid and not (IMAGES_DIR / f"{sid}.jpg").exists():
            # Informational only; don't flood stderr
            pass

    return errors, warnings


def _clean_md_text(text: str) -> str:
    return text.strip().replace("\r\n", "\n")


def _extract_checklist_items(body: str) -> list[str]:
    items: list[str] = []
    seen: set[str] = set()
    for line in body.splitlines():
        if is_placeholder_line(line):
            continue
        m = re.match(r"^\s*-\s+\[[ xX]\]\s+(.+)$", line)
        if not m:
            continue
        raw = m.group(1).strip()
        # Strip inline markdown bold/wikilinks gently? Keep readable text for checklist
        clean = re.sub(r"\[\[([^\[\]|]+)(?:\|([^\]]+))?\]\]", lambda x: x.group(2) or x.group(1), raw)
        clean = re.sub(r"\*\*([^*]+)\*\*", r"\1", clean)
        clean = re.sub(r"`([^`]+)`", r"\1", clean)
        if clean and clean not in seen:
            seen.add(clean)
            items.append(clean)
    return items


def _extract_wikilinks(body: str) -> list[str]:
    fenced_code_re = re.compile(r"```[\s\S]*?```")
    inline_code_re = re.compile(r"`[^`\n]+`")
    wiki_link_re = re.compile(r"\[\[([^\[\]|]+)(?:\|[^\]]+)?\]\]")
    scan_text = inline_code_re.sub("", fenced_code_re.sub("", body))
    seen: set[str] = set()
    ordered: list[str] = []
    for raw in wiki_link_re.findall(scan_text):
        t = raw.strip()
        if t and t not in seen:
            seen.add(t)
            ordered.append(t)
    return ordered


def _parse_sections(body: str) -> list[dict]:
    """Split markdown body into ## sections for structured flexible UI rendering."""
    sections: list[dict] = []
    current_heading = ""
    current_lines: list[str] = []
    for line in _clean_md_text(body).splitlines():
        if line.startswith("# ") and not current_heading and not current_lines:
            # Skip top-level H1 (title already rendered from frontmatter)
            continue
        m = re.match(r"^##\s+(.+)$", line)
        if m:
            if current_heading or any(l.strip() for l in current_lines):
                content = "\n".join(current_lines).strip()
                if content:
                    sections.append({"heading": current_heading, "content": content})
            current_heading = m.group(1).strip()
            current_lines = []
        else:
            if is_placeholder_line(line):
                continue
            current_lines.append(line)
    if current_heading or any(l.strip() for l in current_lines):
        content = "\n".join(current_lines).strip()
        if content:
            sections.append({"heading": current_heading, "content": content})
    return sections


def load_guides() -> list[dict]:
    """Load rules/ and packing/ markdown files into structured guide objects."""
    guides: list[dict] = []
    for sub in (WIKI_DIR / "rules", WIKI_DIR / "packing"):
        if not sub.exists():
            continue
        for fp in sorted(sub.rglob("*.md")):
            fm, body = parse_frontmatter(fp)
            rel_path = fp.relative_to(ROOT).as_posix()
            entry = {
                "id": fp.stem,
                "title": str(fm.get("title", fp.stem)),
                "category": str(fm.get("category", "guide")),
                "last_updated": str(fm.get("last_updated", "")),
                "tags": list(fm.get("tags") or []),
                "path": rel_path,
                "links": _extract_wikilinks(body),
                "checklistItems": _extract_checklist_items(body),
                "sections": _parse_sections(body),
            }
            if fm.get("applies_to"):
                entry["applies_to"] = str(fm["applies_to"])
            if fm.get("status"):
                entry["status"] = str(fm["status"])
            if fm.get("season"):
                entry["season"] = str(fm["season"])
            if fm.get("region"):
                entry["region"] = str(fm["region"])
            guides.append(entry)
    return guides


def build_payload(
    city_coords: dict,
    city_photos: dict,
    spot_docs: list[tuple[Path, dict, str]],
    guides: list[dict],
) -> dict:
    spots = []
    dates = []
    for _, fm, _ in spot_docs:
        if fm.get("status") == "closed":
            continue
        spots.append(build_spot_record(fm))
        if fm.get("updated"):
            dates.append(str(fm["updated"]))
    for g in guides:
        if g.get("last_updated"):
            dates.append(str(g["last_updated"]))
    updated = max(dates) if dates else dt.date.today().isoformat()

    season_order = ["spring", "summer", "autumn", "winter"]
    grouped_guides = {
        "rules": [g for g in guides if g["category"] == "rules"],
        "packingBase": [g for g in guides if g["category"] == "packing"],
        "packingSeasons": sorted(
            [g for g in guides if g["category"] == "packing-season"],
            key=lambda g: season_order.index(g.get("season", "")) if g.get("season", "") in season_order else 99,
        ),
        "packingRegions": [g for g in guides if g["category"] == "packing-region"],
        "retrospective": [g for g in guides if g["category"] == "packing-retrospective"],
    }

    return {
        "meta": {
            "version": "1.1",
            "updated": updated,
            "cityCount": len(city_coords),
            "spotCount": len(spots),
            "guideCount": len(guides),
        },
        "cityCoords": city_coords,
        "cityPhotos": city_photos,
        "spots": spots,
        "guides": grouped_guides,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile and lint TripNote LLM Wiki")
    parser.add_argument("--lint", action="store_true", help="執行完整健康檢查")
    parser.add_argument("--no-write", action="store_true", help="僅檢查，不寫入 data/wiki.json")
    args = parser.parse_args()

    city_coords, city_photos, city_docs = load_cities()
    spot_docs = load_spots()
    errors, warnings = run_lint(city_coords, city_docs, spot_docs)

    if args.lint or errors:
        module_count = sum(
            1
            for sub in (WIKI_DIR / "rules", WIKI_DIR / "packing")
            if sub.exists()
            for _ in sub.rglob("*.md")
        )
        print(f"掃描完成：{len(city_docs)} 個城市、{len(spot_docs)} 個景點／美食、{module_count} 份行前準備模組")
        if errors:
            print(f"\n錯誤 ({len(errors)}):")
            for e in errors:
                print(f" - {e}")
        if warnings:
            print(f"\n提醒 ({len(warnings)}):")
            for w in warnings:
                print(f" - {w}")
        if not errors and not warnings:
            print("一切正常，無錯誤或提醒。")

    if errors:
        return 1

    if not args.no_write:
        guides = load_guides()
        payload = build_payload(city_coords, city_photos, spot_docs, guides)
        OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(
            f"已同步產生 {OUTPUT_JSON.relative_to(ROOT)}："
            f"{payload['meta']['cityCount']} 個城市、{payload['meta']['spotCount']} 筆景點／美食、"
            f"{payload['meta']['guideCount']} 份行前準備模組（updated: {payload['meta']['updated']}）"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
