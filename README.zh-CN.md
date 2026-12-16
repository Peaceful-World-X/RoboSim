<div align="center">
  <h1>RoboSim</h1>
  <p><a href="README.md">English</a> · <strong>简体中文</strong></p>
  <p>
    <img src="https://visitor-badge.laobi.icu/badge?page_id=Peaceful-World-X.RoboSim.web&amp;left_text=visits&amp;left_color=%236B5B52&amp;right_color=%23D97757" alt="访问量">
    <a href="https://github.com/Peaceful-World-X/RoboSim/stargazers"><img src="https://img.shields.io/github/stars/Peaceful-World-X/RoboSim?label=Stars&amp;labelColor=6b5b52&amp;color=875239" alt="GitHub 收藏数"></a>
    <img src="assets/badges/platforms-zh.svg" alt="平台数">
    <img src="assets/badges/tasks-zh.svg" alt="任务数">
  </p>
  <p>按平台、任务类别或名称查找机器人仿真任务，查看机型、场景画面和演示视频。</p>
  <p><strong><a href="https://peaceful-world-x.github.io/RoboSim/?lang=zh">浏览任务目录 →</a></strong></p>
  <a href="https://peaceful-world-x.github.io/RoboSim/?lang=zh"><img src="assets/dataset-browser.png" width="100%" alt="RoboSim 中的双臂叠碗任务"></a>
</div>

## 本地预览

```sh
python3 -m http.server 8000 --directory docs
```

打开 `http://localhost:8000/`。

## 更新目录

在含有 RUAWeb 数据和 FFmpeg 的服务器上运行以下命令。

```sh
python3 scripts/sync_catalog.py --web ../web --jobs 6
```

任务和媒体由各基准项目提供。LIBERO-Pro 2.0 区分训练演示和留出评测回放。RoboTwin 2.0 的全局视角支持切换机型。
