<div align="center">
  <h1>RoboSim</h1>
  <p><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a></p>
  <p>
    <img src="https://visitor-badge.laobi.icu/badge?page_id=Peaceful-World-X.RoboSim.web&amp;left_text=visits&amp;left_color=%236B5B52&amp;right_color=%23D97757" alt="Visits">
    <a href="https://github.com/Peaceful-World-X/RoboSim/stargazers"><img src="https://img.shields.io/github/stars/Peaceful-World-X/RoboSim?label=Stars&amp;labelColor=6b5b52&amp;color=875239" alt="GitHub stars"></a>
    <img src="assets/badges/platforms.svg" alt="Platform count">
    <img src="assets/badges/tasks.svg" alt="Task count">
  </p>
  <p>Find robot simulation tasks by platform, category or name. Preview each task’s robot, scene and available demos.</p>
  <p><strong><a href="https://peaceful-world-x.github.io/RoboSim/?lang=en">Browse tasks →</a></strong></p>
  <a href="https://peaceful-world-x.github.io/RoboSim/?lang=en"><img src="assets/dataset-browser.png" width="100%" alt="A dual-arm robot stacking bowls in RoboSim"></a>
</div>

## Local preview

```sh
python3 -m http.server 8000 --directory docs
```

Open `http://localhost:8000/`.

## Update the catalog

Run the exporter on the RUAWeb data host with FFmpeg installed.

```sh
python3 scripts/sync_catalog.py --web ../web --jobs 6
```

Tasks and media come from the respective benchmarks. LIBERO-Pro 2.0 distinguishes training demos from held-out evaluation replays. RoboTwin 2.0 offers a world view for each available robot.
