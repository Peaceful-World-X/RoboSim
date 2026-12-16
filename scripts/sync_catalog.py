"""Export the public task browser from a RUAWeb web/ directory."""
import argparse
import base64
import hashlib
import fcntl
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
CACHE = SITE.parent / ".media-cache"
DATASETS = {
    "liberopro": "LIBERO-Pro-2.0", "robocoliseum": "RoboColiseum", "dojo": "RoboDojo",
    "ebench": "EBench", "lab": "RoboLab", "casa": "RoboCasa365",
    "twin": "RoboTwin-2.0", "libero": "LIBERO",
}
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
    target = CACHE / digest[:2] / (digest + (".webm" if compact else suffix))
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
    return target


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


def safe_component(value):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", value):
        raise ValueError(f"Invalid media directory or file name: {value!r}")
    return value


def prepare_world_views(row, evidence):
    views = []
    for view in row.get("worldViews", []):
        model = view["model"]
        record = evidence.get(model, {})
        if record and (record["camera"] != "world" or
                       any(record[key] != view[key] for key in ("video", "poster"))):
            raise ValueError(f"World-view source mismatch for {row['id']}/{model}")
        item = dict(model=model, code=safe_component(record.get("code", model.lower().replace(" ", "-"))),
                    camera="world", video=view["video"], poster=view["poster"])
        if record.get("source", "").startswith("https://robotwin-platform.github.io/"):
            item["source"] = record["source"]
        views.append(item)
    return views


def stage_media(catalogs, paths, stage):
    def place(directory, name, src):
        asset = paths[src]
        relative = directory / (safe_component(name) + asset.suffix)
        dest = stage / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.link(asset, dest)
        return relative.as_posix()

    for platform in catalogs:
        for task in platform["tasks"]:
            directory = Path("media", DATASETS[platform["key"]])
            if platform["key"] == "twin":
                directory /= safe_component(task["categories"][0].lower().replace(" ", "-"))
            directory /= safe_component(task["id"])
            task["image"] = place(directory, "frame", task["image"])
            if "poster" in task:
                task["poster"] = place(directory, "poster", task["poster"])
            task["clips"] = [[kind, place(directory, kind, src)] for kind, src in task["clips"]]
            for view in task.get("worldViews", []):
                for field in ("video", "poster"):
                    view[field] = place(directory / "world", view["code"], view[field])


def write_count_badges(catalogs):
    output = SITE.parent / "assets" / "badges"
    output.mkdir(parents=True, exist_ok=True)
    metrics = [
        ("platforms", len(catalogs), "Platforms", "平台", 59),
        ("tasks", sum(len(p["tasks"]) for p in catalogs), "Tasks", "任务", 39),
    ]
    for key, count, en, zh, width in metrics:
        for suffix, label, left in [("", en, width), ("-zh", zh, 38)]:
            right = 14 + 8 * len(str(count))
            total = left + right
            svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="20" role="img" aria-label="{label} {count}">
  <title>{label} {count}</title>
  <clipPath id="edges"><rect width="{total}" height="20" rx="3"/></clipPath>
  <g clip-path="url(#edges)"><rect width="{total}" height="20" fill="#6b5b52"/><rect x="{left}" width="{right}" height="20" fill="#875239"/></g>
  <g fill="white" font-family="Verdana, sans-serif" font-size="11" text-anchor="middle">
    <text x="{left / 2}" y="14">{label}</text><text x="{left + right / 2}" y="14">{count}</text>
  </g>
</svg>
'''
            (output / f"{key}{suffix}.svg").write_text(svg, encoding="utf-8")


def publish(catalogs, paths):
    with tempfile.TemporaryDirectory(dir=CACHE) as work:
        stage = Path(work)
        stage_media(catalogs, paths, stage)
        (stage / "catalog.json").write_text(
            json.dumps(catalogs, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        media = SITE / "media"
        backup = stage / "previous-media"
        if media.exists():
            media.rename(backup)
        try:
            (stage / "media").rename(media)
            os.replace(stage / "catalog.json", SITE / "catalog.json")
        except BaseException:
            if media.exists():
                media.rename(stage / "media")
            if backup.exists():
                backup.rename(media)
            raise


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
    evidence_path = web.parent / "evidence" / "twin-world-sources.json"
    world_sources = read_json(evidence_path) if evidence_path.exists() else {}
    assets = set()
    for platform in catalogs:
        key = platform["key"]
        raw = read_json(web / ("tasks.json" if key == "dojo" else f"catalog/{key}.json"))
        rows = [task_record(key, row) for row in raw]
        if key == "twin":
            groups = read_json(Path(__file__).with_name("robotwin_groups.json"))
            by_id = {task: group for group, tasks in groups.items() for task in tasks}
            if len(by_id) != sum(map(len, groups.values())) or set(by_id) != {r["id"] for r in rows}:
                raise ValueError("Each RoboTwin task must have exactly one primary category")
            for row, source in zip(rows, raw):
                row["categories"] = [by_id[row["id"]]]
                by_model = {v["model"]: v for v in world_sources.get(row["id"], [])}
                views = prepare_world_views(source, by_model)
                if views:
                    row["worldViews"] = views
                    assets.update(v[k] for v in views for k in ("video", "poster"))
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
    publish(catalogs, paths)
    write_count_badges(catalogs)
    print(f"{len(catalogs)} platforms, {sum(len(p['tasks']) for p in catalogs)} entries, {len(set(paths.values()))} assets")


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    with (CACHE / "sync.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        main()
