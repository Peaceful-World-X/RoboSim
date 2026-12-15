"""Export the public task browser from a RUAWeb web/ directory."""
import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "docs"
DOJO_GROUPS = dict(zip("泛化 精度 记忆 长程 开放".split(),
                       ["Generalization", "Precision", "Memory", "Long-Horizon", "Open"]))


class PlatformList(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.item = None
        self.field = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "button" and "data-platform" in attrs:
            self.item = {"key": attrs["data-platform"]}
        if self.item and tag in ("time", "span"):
            self.field = "date" if tag == "time" else "name"

    def handle_data(self, data):
        if self.item and self.field:
            self.item[self.field] = self.item.get(self.field, "") + data.strip()

    def handle_endtag(self, tag):
        if tag in ("time", "span"):
            self.field = None
        if tag == "button" and self.item:
            self.items.append(self.item)
            self.item = None


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def export_asset(source, web, ffmpeg):
    if source.startswith("data:image/jpeg;base64,"):
        data = base64.b64decode(source.split(",", 1)[1], validate=True)
        suffix = ".jpg"
        file = None
    else:
        if not source.startswith("/catalog/"):
            raise ValueError(f"Unexpected media path: {source[:100]}")
        file = (web / source.lstrip("/")).resolve()
        file.relative_to((web / "catalog").resolve())
        data = file.read_bytes()
        suffix = file.suffix
    compact = suffix in (".mp4", ".webm") and len(data) > 1024 * 1024
    digest = hashlib.sha256(data + (b"vp9-480-12-v1" if compact else b"")).hexdigest()[:24]
    target = SITE / "media" / digest[:2] / (digest + (".webm" if compact else suffix))
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent, suffix=target.suffix) as tmp:
            if compact:
                subprocess.run([ffmpeg, "-nostdin", "-y", "-loglevel", "error", "-threads", "1",
                                "-i", str(file), "-map", "0:v:0", "-an", "-filter_threads", "1",
                                "-vf", "fps=12,scale='min(480,iw)':-2,setsar=1", "-c:v", "libvpx-vp9",
                                "-threads", "2", "-deadline", "realtime", "-cpu-used", "7", "-crf", "37",
                                "-b:v", "240k", "-pix_fmt", "yuv420p", tmp.name], check=True)
            else:
                tmp.write(data)
                tmp.flush()
            # Link atomically. Identical inputs can be exported by different workers.
            try:
                os.link(tmp.name, target)
                target.chmod(0o644)
            except FileExistsError:
                pass
    return target.relative_to(SITE).as_posix()


def task_record(key, row):
    ident = row["id"]
    if key == "dojo":
        random = ident.endswith("_random")
        title = re.sub(r"_random$", "", ident).replace("_", " ")
        task = dict(id=ident, name=title[0].upper() + title[1:] + (" (random)" if random else ""),
                    nameZh=row["name"], categories=[DOJO_GROUPS[row["category"]]],
                    robot="ARX X5 × 2", image=row["thumbnail"], layouts=row["layouts"],
                    variant="random" if random else "standard")
    else:
        task = {k: row[k] for k in ("id", "name", "nameZh", "categories", "robot", "image", "split") if k in row}
    if row.get("mainPoster"):
        task["poster"] = row["mainPoster"]
    clips = []
    episode_kind = {"Training": "training", "Held-out evaluation": "replay"}.get(row.get("split"))
    if row.get("overlookVideo"):
        clips.append(["overlook", row["overlookVideo"]])
    if row.get("videoSuccess") and row.get("video"):
        clips.append([episode_kind or "success", row["video"]])
    if row.get("referenceVideo"):
        clips.append([episode_kind or "demo", row["referenceVideo"]])
    task["clips"] = clips
    return task


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--web", type=Path, default=SITE.parents[1] / "web")
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--ffmpeg", default=shutil.which("ffmpeg") or "ffmpeg")
    args = parser.parse_args()
    web = args.web.resolve()
    platforms = PlatformList()
    platforms.feed((web / "index.html").read_text(encoding="utf-8"))
    if not platforms.items:
        raise ValueError("No date-tagged platform buttons in the source catalog")
    catalogs = sorted(platforms.items, key=lambda p: p["date"], reverse=True)
    assets = set()
    for platform in catalogs:
        key = platform["key"]
        raw = read_json(web / ("tasks.json" if key == "dojo" else f"catalog/{key}.json"))
        rows = [task_record(key, row) for row in raw]
        if len({row["id"] for row in rows}) != len(rows):
            raise ValueError(f"Duplicate task IDs in {key}")
        platform["tasks"] = rows
        for row in rows:
            assets.add(row["image"])
            if row.get("poster"):
                assets.add(row["poster"])
            assets.update(path for _, path in row["clips"])
    sources = sorted(assets)
    with ThreadPoolExecutor(args.jobs) as pool:
        paths = dict(zip(sources, pool.map(lambda src: export_asset(src, web, args.ffmpeg), sources)))
    for platform in catalogs:
        for row in platform["tasks"]:
            for key in ("image", "poster"):
                if key in row:
                    row[key] = paths[row[key]]
            row["clips"] = [[kind, paths[path]] for kind, path in row["clips"]]
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=SITE, delete=False) as tmp:
        json.dump(catalogs, tmp, ensure_ascii=False, separators=(",", ":"))
        tmp.write("\n")
    os.chmod(tmp.name, 0o644)
    os.replace(tmp.name, SITE / "catalog.json")
    print(f"{len(catalogs)} platforms, {sum(len(p['tasks']) for p in catalogs)} entries, {len(set(paths.values()))} assets")


if __name__ == "__main__":
    main()
