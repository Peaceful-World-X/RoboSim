<div align="center">
  <h1>RoboSim</h1>
  <p>
    <a href="https://peaceful-world-x.github.io/RoboSim/"><strong>Open the dataset browser</strong></a>
    ·
    <a href="https://github.com/Peaceful-World-X/RoboSim">Star on GitHub</a>
  </p>
  <p>
    <a href="https://peaceful-world-x.github.io/RoboSim/">
      <img src="assets/dataset-browser.png" width="100%" alt="RoboSim dataset browser showing RoboDojo tasks and a two-arm robot stacking bowls">
    </a>
  </p>
</div>

Browse robotics datasets by platform, category and task in English or Chinese. Select a task to see its robot, dataset frame and available demonstrations. LIBERO-Pro 2.0 separates training and held-out evaluation. The evaluation preview opens on the initial frame and offers a separate model replay.

## Preview locally

Serve the published files with Python 3 and open `http://localhost:8000/`.

```sh
python3 -m http.server 8000 --directory docs
```

## Update the catalog

RoboSim can sit inside a RUAWeb checkout. Its exporter reads the platform names and date labels from the parent task picker, the RoboDojo task manifest, and the other platform manifests and media under `web/catalog/`. Image and video paths in the exported catalog are relative to the site. The checked-in snapshot runs independently on GitHub Pages.

```sh
python3 scripts/sync_catalog.py --web ../web --jobs 6
```

Run the export on the data host with Python 3 and FFmpeg with VP9 support. Use `--ffmpeg /path/to/ffmpeg` to select a binary. The exporter caches media by content on the data host and rebuilds the published tree under `docs/media/<dataset>/<task-id>/`. Each task folder contains its frame, available poster and named clips. Larger clips are encoded at up to 480 pixels wide and 12 fps for browser playback. Commit updated files under `docs/` and push to `main`. GitHub Pages publishes that branch's `/docs` directory.

RoboSim groups the 50 RoboTwin 2.0 tasks into Pick and Place (29), Sorting and Stacking (6), Bimanual Cooperation (2), and Tool Use and Interaction (13). The task-to-category mapping is in [scripts/robotwin_groups.json](scripts/robotwin_groups.json). RoboTwin 2.0 opens each task on its official world camera. The robot selector lists the available models for that task. Each model has its own clip and poster under `docs/media/RoboTwin-2.0/<category>/<task-id>/world/`. The catalog includes the original video URL for each world view.

## Datasets and credits

Task definitions, robot models and preview media come from the corresponding benchmark and demonstration datasets imported by RUAWeb. Dates are the catalog's YYMM labels. A successful-demo label is carried over from the source task record. Other clips have separate demo, overhead-view, or model-replay labels.

| Platform | Entries |
| --- | ---: |
| LIBERO-Pro 2.0 | 40 |
| RoboColiseum | 77 |
| RoboDojo | 54 |
| EBench | 26 |
| RoboLab | 120 |
| RoboCasa365 | 365 |
| RoboTwin 2.0 | 50 |
| LIBERO | 130 |

The header links to this repository for starring. Its page-view badge uses the same visitor-badge service as [LeRobot TraceLab](https://github.com/Peaceful-World-X/LeRobot_TraceLab), with the separate counter ID `Peaceful-World-X.RoboSim.web`.
