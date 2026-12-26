# VisionTrack AI — Technical Design Document (v0.1)

**Status:** Draft for review — no implementation code written yet
**Date:** 2026-12-26
**Requirements:** [INFO.md](INFO.md) · **Class taxonomy:** [CLASSES.md](CLASSES.md)

---

## 1. Design principles

1. **Thin vertical slice first.** The six core features (F1–F6) end-to-end
   before any optional surface. No feature enters v0.1 without explicit approval.
2. **Small, boring modules.** One job per file; plain dataclasses; explicit data
   flow; no plugin systems or speculative abstractions.
3. **Honest by construction.** The taxonomy layer decides what a model class
   means; unsupported classes never reach tracking, counting or the screen.
4. **UI never blocks.** Capture and inference run off the UI thread; the UI
   paints the latest annotated frame at its own pace and drops stale frames.
5. **One source of truth for numbers.** Every displayed statistic is computed
   from real processed frames with a documented definition.
6. **Reuse proven v1 pieces sparingly.** The old project's threading model,
   ByteTrack integration, trail/hysteresis logic and dark theme are proven
   references, but only the parts needed for the six features are rewritten.

---

## 2. v0.1 scope

### In scope
- Detection (YOLO11n, pretrained COCO weights, mapped to the 30 supported
  canonical target classes: 26 direct + 4 approximate).
- ByteTrack tracking IDs, visible vs recently-lost state.
- Fading motion trails, 8-way direction, motion arrows (image-plane px/s).
- Live object counting (total + per-class) and session unique-track count.
- Confidence scores in labels and an adjustable confidence threshold.
- Live FPS and average inference latency statistics.
- One-window Studio UI, compact settings panel, Help dialog.
- Camera, demo clip and video-file sources; friendly error/recovery overlays.

### Out of scope (see INFO §3)
Exhibition mode, analytics sidebar, charts, event log, CSV/JSON export,
snapshot/recording, virtual line/zone counting, multi-page settings, custom
model training, packaging/installers, cloud/remote access. Anything not in
scope requires an explicit decision and an update to this document first.

---

## 3. Architecture

### 3.1 High-level data flow

```
            UI thread (Qt event loop, ~30 Hz paint timer)
   ┌──────────────────────────────────────────────────────────────┐
   │ MainWindow / VideoCanvas / Metrics strip / Settings / Help   │
   └───────────────▲───────────────────────────┬──────────────────┘
                   │ display slot (latest       │ commands: start/stop/
                   │ annotated frame + stats)   │ pause/resume/reset/apply_config
                   │                            ▼
   ┌───────────────┴──────────────────────────────────────────────┐
   │ Pipeline (QObject): state machine, config, threads, signals  │
   │   signals: stateChanged, frameAvailable, errorOccurred,      │
   │            toast, sourceChanged                              │
   └───────▲───────────────────────────────────┬──────────────────┘
           │ latest-frame mailbox              │ raw frame copy
           │ (single slot, drop stale)         ▼
   ┌───────┴──────────┐              ┌────────────────────────────┐
   │ Capture thread   │              │ Processing thread          │
   │ CameraSource /   │              │ Detector (YOLO11n +        │
   │ VideoSource      │              │  ByteTrack via Ultralytics)│
   │ open/read/close  │              │  → COCO→canonical mapping  │
   └──────────────────┘              │  → class filter            │
                                     │  → TrackManager            │
                                     │  → TrailStore              │
                                     │  → SessionStats            │
                                     │  → renderer.render_frame   │
                                     │  → publish display slot    │
                                     └────────────────────────────┘
```

- **Capture thread** owns the source handle, reads frames, writes only the
  newest raw BGR frame into the mailbox under a condition variable (older
  unread frames are overwritten), and closes the source on stop.
- **Processing thread** waits for a raw frame, runs detection+tracking under a
  single lock, maps/filters classes, updates tracks/trails/stats, renders the
  annotated frame, stores the display snapshot (annotated BGR, raw BGR copy for
  optional debug? not needed — only annotated), and emits `frameAvailable`.
  Records latency around the inference+tracking call only.
- **UI thread** polls the display slot on a 30 Hz timer (or repaints on
  `frameAvailable`, coalesced), converts to `QImage`, updates the metrics strip
  at ~10 Hz, and sends commands. It never awaits inference.

### 3.2 State machine

States: `idle`, `starting`, `running`, `paused`, `error`, `ended`.

| From | Action | To |
|---|---|---|
| idle / ended | Start | starting → running (first frame) |
| starting | source open fails | error (friendly title/message) |
| starting | stop | idle |
| running | Pause | paused (processing waits; capture may keep latest frame or pause reading — simplest: processing waits and mailbox keeps latest) |
| paused | Resume | running |
| running / paused | Stop | idle (threads joined, resources released, display cleared) |
| running / starting | video EOF (loop off) | ended (friendly Replay overlay) |
| running / starting / paused | unrecoverable error | error |
| error | Stop | error (sticky until a config recovery/start) |
| error / ended | apply_config / Start with valid config | starting → running |

`apply_config(new_cfg)` decision table:

| Changed keys | Behaviour |
|---|---|
| `source_type`, `camera_index`, `video_path`, `loop_video` | Source changed: if active, restart session (new epoch, clear trails; reset session stats). |
| `model_path`, `device` | Model changed: restart session. |
| `imgsz`, `conf`, `iou`, `enabled_classes`, `track_buffer` | Detection change: keep running; reset tracker, trails, epoch; toast "Tracking restarted"; keep session cumulative unique-track set via epoch-tagged UIDs. |
| `forget_timeout_s`, `motion_threshold`, `trail_seconds`, `trail_points`, `trail_thickness` | Hot-apply configuration (trail store reconfigured/pruned). |
| `show_boxes`, `show_labels`, `show_ids`, `show_confidence`, `show_trails`, `show_arrows` | Hot-apply render options. |

Config is snapshotted into the pipeline (deep copy); later external mutation of
the caller's object never leaks in.

---

## 4. Module layout

Target: ~12 small modules under `app/` plus launcher, tests, docs. Names may be
adjusted slightly during implementation; responsibilities are the contract.

| File | Responsibility | Key contents |
|---|---|---|
| `main.py` | Launcher: `QApplication`, theme, logging, exception guard, show `MainWindow`. | ~80 lines |
| `app/logging_setup.py` | Rotating file log (`outputs/logs/app.log`, 1 MB × 3) + console. | `setup_logging()` |
| `app/config.py` | `AppConfig` dataclass, defaults, validation/clamping, atomic load/save `config/settings.json`, path resolution. | `AppConfig`, `load()`, `save()`, `to_dict()`, `from_dict()` |
| `app/taxonomy.py` | Canonical target taxonomy (118 classes) + fixed COCO→canonical mapping (30 rules) + coverage helpers. **No Qt/CV/model imports.** | `CATEGORIES`, `TARGET_CLASSES`, `COCO_MAPPINGS`, `map_coco_class()`, `supported_classes()`, `coverage_summary()` |
| `app/sources.py` | Source abstraction: camera enumeration/opening, video probing and frame reading, bundled demo fallback. | `CameraSource`, `VideoSource`, `probe_video()`, `list_cameras()`, `create_source()`, `SourceError`, `SourceEnded` |
| `app/detector.py` | YOLO11n model validation/loading, device resolution, ByteTrack tracker YAML generation, one detect+track call returning raw tracked detections. | `Detector`, `DetectorError`, `validate_model_path()`, `resolve_device()` |
| `app/tracking.py` | Canonical `Track` state, ID epoch tagging, EMA velocity/speed/8-way direction, visible/lost/expired lifecycle; `TrailStore` bounded fading point history. | `Track`, `TrackManager`, `TrailStore`, `track_color()`, `Detection` |
| `app/stats.py` | Session statistics: live counts, per-class counts, unique UIDs, FPS window, inference latency window, snapshot dict. | `SessionStats`, `StatsSnapshot` |
| `app/renderer.py` | Pure function drawing overlays + HUD onto a copy of the BGR frame using PIL (fast DejaVu Sans fonts) or OpenCV fallback. | `RenderOptions`, `render_frame()` |
| `app/pipeline.py` | Qt `QObject` pipeline: state machine, threads, mailbox, display slot, commands, signals, hot/restart config logic, error mapping. | `Pipeline`, state constants |
| `app/ui/theme.py` | Palette tokens, dark QSS, font setup (Lato + fallbacks), small vector icons/logo mark. | palette constants, `apply_theme()`, `icon()` |
| `app/ui/widgets.py` | `VideoCanvas` (letterboxed paint, idle/error overlays, overlay HUD), `StatTile`, `StatusChip`, `ClassCountStrip`, `Toast`. | |
| `app/ui/settings_dialog.py` | Single compact validated settings panel (model, thresholds, resolution, tracking/trail/motion values, overlay defaults). | `SettingsDialog`, `result_config()` |
| `app/ui/main_window.py` | Single-window layout, actions/shortcuts, pipeline wiring, metrics refresh, class selector menu, Help dialog. | `MainWindow`, `HelpDialog` |
| `tests/` | `unittest` suite (stdlib; no pytest dependency). | see §11 |
| `scripts/ui_check.py` | End-to-end UI smoke on a real display with screenshots in `outputs/ui_shots/`. | |

**Dependency direction:** `config` → (none); `taxonomy` → (none);
`sources` → `config`; `detector` → `config`, `tracking.Detection`;
`tracking` → (none); `stats` → (none); `renderer` → `config`, `taxonomy`;
`pipeline` → all backend; `app/ui/*` → `pipeline`, `config`, `taxonomy`, `theme`.
No UI imports inside backend modules, so backend tests run headless.

---

## 5. Data contracts

### 5.1 Taxonomy objects (`app/taxonomy.py`)

```python
@dataclass(frozen=True)
class TargetClass:
    id: str                 # stable snake_case, e.g. "mobile_phone"
    display_name: str       # e.g. "Mobile phone"
    category: str           # "people" | "electronics" | "school" | "household" | "food" | "toys" | "nature"
    index: int              # 1..118 stable order from CLASSES.md
    status: str             # "direct" | "approx" | "custom"  (COCO coverage in v0.1)

@dataclass(frozen=True)
class CocoMapping:
    coco_id: int            # 0..79 raw YOLO class id
    coco_name: str          # raw COCO label, e.g. "cell phone"
    target_id: str          # canonical TargetClass.id
    mode: str               # "direct" | "approx"
```

- `TARGET_CLASSES` contains all 118 entries in numeric order; `TARGET_BY_ID`
  lookup; `CATEGORIES` ordered display metadata.
- `COCO_MAPPING_BY_ID` has exactly 30 entries (verified by tests). Raw COCO
  classes outside it return `None` and are dropped **before** tracking.
- `custom` classes exist in the taxonomy now (for UI coverage info and future
  models) but are never passed to the detector in v0.1.

### 5.2 Detector and tracked detection

- `Detector.track(frame, ..., classes: list[int] | None)` wraps Ultralytics
  `model.track(frame, persist=True, tracker=<generated yaml>, conf, iou, imgsz,
  classes=<raw COCO ids>, verbose=False, device=...)`; returns a list of:
  `RawTrack(coco_id, confidence, bbox_xyxy, track_id)`.
- Passing `classes=<raw COCO ids for enabled canonical classes>` at the
  Ultralytics call means unsupported/disabled COCO classes are filtered inside
  the model wrapper before ByteTrack sees them. (If a raw ID feeds two target
  classes — none do in the 30-rule map — disambiguation happens after.)
- Tracker reset: recreate/reset track state (fresh Ultralytics tracker state via
  new tracker YAML/persist reset); epoch increments in the pipeline.

### 5.3 Track and trail state (`app/tracking.py`)

- `Track`: `id` (ByteTrack ID), `uid = epoch * 1_000_000 + id` (unique across
  resets), `target_id`, `approx: bool`, `bbox`, `confidence`, `first_seen`,
  `last_seen`, `visible`, `vx`, `vy`, `speed` (px/s), `direction`
  (`N, NE, E, SE, S, SW, W, NW`).
- `TrackManager.update(detections, now)`:
  - Marks all tracks not matched this frame as not visible; matched tracks are
    updated and marked visible.
  - Creates new `Track` for unseen IDs (assigns UID + first trail point).
  - Expires non-visible tracks after `forget_timeout_s`; everything not in
    current detections is "recently lost".
  - Velocity: `dt = now - prev_time`; instant `(dx/dt, dy/dt)`; EMA with
    `alpha = 0.35`: `v = alpha*v_new + (1-alpha)*v_old`; `speed = hypot(vx,vy)`;
    on first observation velocity = 0. Direction computed from `atan2(vy, vx)`
    8-way; `speed < motion_threshold` shows no arrow.
- `TrailStore`: per track ID deque of `(t, x, y)` at box centre; cap
  `trail_points` (default 48); prune entries older than `trail_seconds`
  (default 1.5 s) each update; delete when track expires/reset; `clear()`;
  `configure(points, max_age_s)` rebuilds/limits immediately.

### 5.4 Statistics (`app/stats.py`)

| Field | Definition |
|---|---|
| `objects_now` | Number of visible tracks in the latest processed frame. |
| `visible_by_class` | Dict `target_id -> count` over visible tracks (display order by taxonomy index). |
| `recently_lost` | Number of tracks that are within forget timeout but not visible. |
| `unique_tracks` | Count of distinct epoch-tagged UIDs created during the session (survives tracker resets; reset button clears it). |
| `fps` | Measured processing rate: `(n-1) / (t_last - t_first)` of processed frame timestamps within a 2.0 s sliding window (0 until ≥2 samples). |
| `avg_inference_ms` | Arithmetic mean of the inference+tracking step wall times over the last 30 processed frames. |
| `frame_size` | `(width, height)` of the source frame. |
| `frame_index` | Processed frame counter since session start. |

`SessionStats.update(tracks, now, inference_ms, frame_w, frame_h)` is pure and
unit-testable. `snapshot()` returns a plain dict safe to hand to the UI.

### 5.5 Configuration (`config/settings.json`)

Defaults for v0.1 (all validated/clamped on load; corrupt file → defaults with
a log warning; atomic save via temp file + replace):

| Field | Default | Notes |
|---|---|---|
| `source_type` | `"camera"` | `"camera"` or `"video"` |
| `camera_index` | `0` | |
| `video_path` | `"assets/sample/person-bicycle-car-detection.mp4"` | relative to project root |
| `loop_video` | `true` | demo clip loops; user files may loop too |
| `model_path` | `"yolo11n.pt"` | bundled; no runtime download |
| `device` | `"auto"` | auto → CUDA if available else CPU |
| `imgsz` | `416` | allowed 320/416/512/640 |
| `conf` | `0.35` | clamp 0.10–0.90 |
| `iou` | `0.45` | clamp 0.10–0.90 |
| `enabled_classes` | all 30 supported canonical IDs | list of canonical IDs; must be non-empty subset of supported 30 |
| `track_buffer` | `30` | ByteTrack lost-track frames |
| `forget_timeout_s` | `2.0` | clamp 0.5–10.0 |
| `trail_seconds` | `1.5` | clamp 0.3–6.0 |
| `trail_points` | `48` | clamp 8–120 |
| `trail_thickness` | `2` | clamp 1–6 |
| `motion_threshold` | `12.0` px/s | clamp 1–500 |
| `show_boxes`, `show_labels`, `show_ids`, `show_confidence`, `show_trails`, `show_arrows` | `true` | display hot-apply |
| `config_version` | `1` | future migrations |

Approximate mappings are enabled by default together with direct mappings (see
INFO open question 2); labels always carry `≈`. Unknown canonical IDs in
`enabled_classes` are dropped; if nothing valid remains, defaults are used.

---

## 6. Tracking, trails and rendering details

### 6.1 Tracker epoch and ID honesty

- Display uses the raw ByteTrack numeric ID (`ID 7`).
- Stats identify objects by `uid = epoch * 1_000_000 + track_id` so a tracker
  reset (config change) never makes a reused ByteTrack ID look like the same
  tracked object; the session unique-track set keeps old UIDs and adds new ones.
- Reset (`Ctrl+R`) clears tracks, trails, stats, and starts a fresh epoch
  (new IDs may again start at 1 but are counted as new session UIDs) — it also
  resets the session unique set to zero.
- We do **not** implement appearance re-ID; after occlusion/dense overlap the
  tracker may assign a new ID. This is documented in Help and README.

### 6.2 Colour and label rules

- Color per ByteTrack ID from a fixed high-contrast palette (cyan, violet,
  amber, emerald, rose, sky, orange, teal …) — stable for the track's lifetime.
- Label pill above the box: `ID 7 · Laptop 91%`; approximate: `ID 3 · Glass ≈
  64%`. When ID/confidence toggles are off, omit those segments; class name
  always reflects the canonical display name.
- Box thickness scales slightly with frame size but stays legible and clamped.
- Trails: polyline through recent centres, older segments dimmer/thinner;
  skip tracks with < 2 points. Motion arrow from the centre along normalized
  smoothed velocity, length scaled by speed and clamped inside the frame; only
  when `speed ≥ motion_threshold`.
- HUD (top-left, subtle): `Objects 4 · Tracks 11 · 8.2 FPS`. All drawing
  happens on a copy of the BGR frame; the renderer never mutates its input and
  must tolerate empty/malformed tracks and tiny frames.
- Fonts: DejaVu Sans Condensed (system) via PIL for label pills; Lato for Qt UI
  with system fallback.

---

## 7. UI design

### 7.1 Window layout (single Studio window, no modes)

```
┌────────────────────────────────────────────────────────────────────────────────────┐
│ ◆ VisionTrack AI   [Camera 0] [● Running] [8.2 FPS] [121 ms]        [Settings] [Help] │
├────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                    │
│                         VideoCanvas — annotated live feed                          │
│                    (16:9 letterboxed, boxes, labels, trails, arrows)               │
│                                                                                    │
├────────────────────────────────────────────────────────────────────────────────────┤
│ [Objects now 4] [Unique tracks 11] [FPS 8.2] [Avg inference 121 ms]   Person 2 · … │
├────────────────────────────────────────────────────────────────────────────────────┤
│ [Start] [Pause] [Reset] │ Source: Camera 0 ▼ │ ☑Boxes ☑Labels ☑IDs ☑Trails ☑Arrows │
│                                             │ Classes (30 supported) ▼               │
├────────────────────────────────────────────────────────────────────────────────────┤
│ yolo11n.pt · 416 px · CPU · 1280×720 · 30 of 118 classes supported (88 need model) │
└────────────────────────────────────────────────────────────────────────────────────┘
```

- Default window ~1360×840, minimum ~1040×680; resizes gracefully (video keeps
  aspect ratio, controls wrap/scroll horizontally if needed).
- Theme: graphite background `#0B1118`, panel `#111A24`, card border `#223044`,
  primary text `#E9EFF7`, soft text `#B9C6D6`, muted `#7E8FA4`, cyan accent
  `#22D3EE`, blue secondary `#3B82F6`, warning `#FBBF24`, error `#F87171`,
  success `#34D399`. Lato 9–20pt. Rounded 10–14px cards, subtle borders, no
  gradients overload.
- Bottom control bar content:
  - `Start` (idle/ended/error → starts current config; running → disabled),
    `Pause/Resume` (running/paused), `Reset` (clears stats/tracks/trails while
    keeping the source running; if idle clears nothing).
  - Source selector: `Camera 0 …`, `Demo clip (loops)`, `Choose video file…`,
    `Refresh cameras` (maybe in settings). Choosing a source updates config and
    starts if a session was active, otherwise stays idle.
  - Overlay toggle chips (checkable, hot-apply): Boxes, Labels, IDs, Trails,
    Arrows. Confidence is part of Labels.
  - `Classes ▼`: menu with checkable actions grouped by category, only the 30
    supported classes, `(approx.)` suffix for proxies; quick actions
    `All supported (30)`, `Direct only (26)`, `None`; enforces ≥1 selected;
    changes restart tracking (new IDs) while keeping session stats.
- Settings dialog (one compact scrollable panel, grouped cards):
  - **Model:** model path field + Browse + hint ("bundled yolo11n.pt"); device
    combo (Auto/CPU, CUDA if available).
  - **Detection:** processing resolution combo (320 fastest, 416 balanced
    default, 512 better small objects, 640 most precise/slowest), confidence
    threshold slider (10–90%, default 35), IoU slider (10–90%, default 45).
  - **Tracking & motion:** track buffer (frames), forget timeout (s), trail
    length (s), trail points, trail thickness, motion threshold (px/s).
  - **Display defaults:** overlay checkboxes.
  - Validation before apply (numeric ranges, model file exists/non-empty);
    inline error message and jump to field; `Restore defaults`; `Cancel` /
    `Apply settings`. Saved to `config/settings.json`.
- Help dialog (F1): concise explanation of detection vs tracking; metric
  definitions; coverage statuses (Direct/Approx/Custom, 30 supported of 118);
  shortcuts; limitations (ByteTrack ID switches, px/s not real speed, pretrained
  COCO limitations).
- Overlays:
  - Idle: source icon, "Ready to track", primary button `Start camera`, link
    `Use demo clip` (and `Choose video file…`).
  - Starting: busy spinner + "Starting session…".
  - Error: warning icon, friendly title/message, buttons `Retry`, `Run demo
    clip` (for camera/video errors) and `Choose video…` when relevant.
  - Ended (video finished, loop off): message + `Replay` + `Choose video…`.
  - Paused: subtle "Paused — press Space to resume" badge over feed.
- Shortcuts: `Space` pause/resume, `Ctrl+R` reset, `Ctrl+,` settings, `F1` or
  `H` help; dialogs capture Escape to close. No snapshot/recording/exhibition
  shortcuts exist in v0.1.

### 7.2 Feedback and states

- `toast` signal for transient confirmations (e.g. "Tracking restarted — new
  IDs", "Session reset", "Settings applied").
- Top bar chips: source name, state (`Idle`, `Starting`, `Running`, `Paused`,
  `Error`, `Ended`), FPS, inference ms; model chip in footer or top bar.
- Empty video state shows quick "Run demo clip" so a missing webcam never
  blocks a demo.

---

## 8. Sources, errors and lifecycle

- **Cameras:** enumerate via Linux V4L2 device names (`/dev/video*`); dedupe
  metadata nodes when names indicate metadata/IR duplicates only if safe (v1
  exposed both HP camera and IR node; keep listing real capture nodes, prefer
  index order). Open with backend default, request 1280×720 MJPG if available
  (falls back silently); verify first read; on failure raise `SourceError`
  with friendly text ("Camera 0 is unavailable or in use…").
- **Video files:** `probe_video` validates existence, opens with OpenCV,
  returns width/height/fps/frame count; `VideoSource` reads sequentially; at
  EOF raises `SourceEnded` unless `loop` is true (then seek to 0 and continue).
  Missing/corrupt file → friendly `SourceError`.
- **Demo clip:** `assets/sample/person-bicycle-car-detection.mp4` (CC BY 4.0,
  Intel IoT DevKit sample-videos; re-add and credit in
  `assets/sample/README.md` before implementation acceptance). Used by demo
  button and tests.
- **Model:** `validate_model_path` rejects empty/missing/directory files with
  friendly message containing "yolo11n.pt"; first load prints/logs loading;
  warmup inference on a blank frame to avoid slow first real frame; load errors
  wrapped in `DetectorError`.
- **Shutdown:** `Pipeline.shutdown()` sets stop event, wakes condition
  variables, joins both threads with timeout (≤3 s each), releases capture,
  closes log handlers. `closeEvent` calls it; process exits cleanly even while
  running.
- **Logging:** rotating file `outputs/logs/app.log` + console; log state
  changes, config apply decisions, errors, startup summary. No frame contents
  logged.

---

## 9. Performance budget

Measured on the target laptop (i5-8350U, 8 threads, CPU-only, shared desktop
load; timings vary ±30–60%) with the previous YOLO11n prototype:

| Configuration | Inference per frame (approx) | Effective processing |
|---|---|---|
| YOLO11n, `imgsz=416` (default) | ~100–190 ms | ~5–9 FPS |
| YOLO11n, `imgsz=512` | ~140–300 ms | ~3.5–6 FPS |
| YOLO11n, `imgsz=640` | ~190–330 ms | ~3–5 FPS |
| YOLO11s, `imgsz=416` (optional if bundled) | ~200 ms | ~5 FPS |

Design budgets:
- Capture reads decoupled from inference; stale frames dropped (no latency
  build-up when inference is slower than source FPS).
- UI repaint ≤30 Hz, metrics refresh ~10 Hz, controls respond <100 ms.
- No per-frame allocation explosions: trail/event/history structures bounded;
  QImage conversion of annotated frame happens once per display update; frame
  copies only where needed (source→processing, render copy).
- Steady-state RSS target <1.5 GB (PyTorch CPU runtime dominates).
- Startup: QApplication ready ≤1.5 s; first session model load ≤10 s (cold),
  subsequent starts ~1–2 s; "Starting session…" overlay shown meanwhile.
- Default resolution 416; 512/640 are opt-in with visible performance hint.

---

## 10. Configuration changes and reset semantics (summary)

| Action | Tracker/trails | Display | Session stats |
|---|---|---|---|
| Toggle overlay chip / show flags | untouched | immediate | untouched |
| Change trail seconds/points/thickness, motion threshold, forget timeout | reconfigured/pruned | immediate | untouched |
| Change confidence / IoU / imgsz / classes / track buffer | reset (new epoch, trails cleared) | immediate | cumulative unique tracks kept; live counts refresh from new tracks; toast "Tracking restarted" |
| Change source / model / device | session restarts | idle/starting/running | reset to zero |
| Reset (Ctrl+R) | cleared, new epoch | immediate | all counters/windows/lists zeroed |
| Stop | threads stopped, resources released | idle overlay | cleared next start |

---

## 11. Testing and verification plan

Runner: stdlib `unittest` (no pytest needed).
Command (from project root): `.venv/bin/python -m unittest discover -s tests -v`.

| Test file | What it proves |
|---|---|
| `test_taxonomy.py` | 118 unique target classes; category counts 15/17/17/30/14/11/14; 30 COCO mappings, 26 direct + 4 approx, unique COCO IDs, mapped target IDs valid, status matches CLASSES.md; unmapped COCO IDs (airplane 4, sports ball 32, car 2, bottle? mapped) return None; duplicate names resolved (Calculator once, Water bottle once); display names non-empty; `supported_classes()` count 30. |
| `test_config.py` | Defaults, clamping/validation, corrupt/missing file handling, atomic save round-trip, enabled_classes validation (non-empty subset of supported), path resolution. |
| `test_tracking.py` | Stable IDs across frames, duplicate/None ID guard, visible vs lost vs expiry, EMA velocity/speed, 8-way directions, motion threshold, epoch-tagged UID uniqueness across resets, configure/clear. |
| `test_trails.py` | Minimum 2 points to draw, max points cap, age pruning, gap/expiry removal, configure shrink/grow, reset. |
| `test_stats.py` | Objects now/per-class counts from visible tracks, unique-track counting across epochs, FPS window math, rolling latency average, reset clears all, snapshot shape. |
| `test_renderer.py` | Each overlay toggle changes output as expected, approximate marker rendered, labels include ID/class/conf, malformed/tiny/out-of-bounds input safe, input frame not mutated. |
| `test_sources.py` | Probe sample/missing/corrupt video, loop vs end of stream, camera failure message, duplicate-handle guard, factory. |
| `test_detector.py` | Real CPU inference on Ultralytics `bus.jpg`: person detected and mapped to canonical `person`; unsupported classes dropped; tracked IDs stable across two frames; reset tracker starts new epoch; class filtering; friendly missing-model error. |
| `test_pipeline.py` | Headless Qt (`QCoreApplication`) full cycle on demo clip: idle → starting → running → frames with annotated output, stats fields, pause/resume, reset stats, class/detection config change resets tracking, stop → idle, restart; missing video → error → recover via demo clip; short clip loop off → ended → replay. |
| `scripts/ui_check.py` | Real-display smoke: launch window, start demo, grab screenshots (idle/running/paused/settings/class menu/help/error overlay), verify state & display sequence, stop. Saves `outputs/ui_shots/*.png`; resets settings to defaults at end. |

Manual verification before claiming done:
1. Run full test suite; record exact command + result.
2. Run `scripts/ui_check.py` on the real display; inspect screenshots.
3. Real webcam run: start, boxes/labels/IDs/trails/arrows, pause/resume,
   class filter, resolution change, reset, stop, close app cleanly.
4. Demo clip run (including loop), missing-camera recovery path (if reproducible
   by selecting an invalid camera index or temporarily using a fake path).
5. Verify class honesty: no non-target COCO class appears; approx labels marked.

**Definition of Done for v0.1:** all six features' acceptance criteria in
INFO §5 pass; tests pass; UI smoke passes; README with launch instructions,
metric definitions, coverage table and limitations; git commit(s) clean.

---

## 12. Milestones (no coding until M0 is approved)

| Milestone | Deliverable | Exit check |
|---|---|---|
| **M0 — Docs** | INFO.md, CLASSES.md, DESIGN.md reviewed; open questions answered (or defaults accepted). | User approves docs; scope frozen. |
| **M1 — Backend core** | `taxonomy`, `config`, `sources`, `detector`, `tracking`, `stats`, `renderer` implemented with unit tests; demo clip re-added with attribution. | `test_taxonomy`, `test_config`, `test_sources`, `test_detector`, `test_tracking`, `test_trails`, `test_stats`, `test_renderer` pass; a small CLI/smoke script or test renders one annotated frame from the demo clip. |
| **M2 — Pipeline** | `pipeline` state machine, threads, mailbox, config apply rules, headless integration tests. | `test_pipeline` passes (demo clip full cycle, error recovery, ended/replay). |
| **M3 — UI** | `theme`, `widgets`, `main_window` with live feed, metrics, controls, overlays; launcher. | Window runs demo clip + camera; stats live; overlays toggles work. |
| **M4 — Polish** | Settings dialog, class menu, Help dialog, error/ended overlays, shortcuts, README. | `scripts/ui_check.py` passes with screenshots reviewed; manual webcam check passes. |
| **M5 — Verify & archive** | Full test suite run, git commit, short final report; optional GitHub archive. | All tests pass; commit recorded; honest limitations + results reported. |

Each milestone is a thin layer; avoid starting the next before the exit check
passes. Estimated total effort is intentionally small compared with v1.

---

## 13. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Scope creep back toward v1 features | Delays core, recreates bloat | Explicit out-of-scope list in INFO §3; changes require doc update + approval. |
| CPU FPS too low on target laptop | Feels laggy | Default 416 px YOLO11n; drop stale frames; UI decoupled; 512/640 opt-in with warnings; honest measured FPS. |
| Small objects (phone, keys) missed | Demo underwhelms | Phone supported via higher resolution as opt-in; Help explains resolution trade-off; custom training roadmap for tiny classes; no false promises. |
| Users expect all 118 classes immediately | Perceived failure | Taxonomy UI/Help clearly shows 30 supported (26 direct + 4 ≈) vs 88 custom; classes menu lists only supported ones; README coverage table. |
| Approx proxies wrong (e.g. bottle → Water bottle) | Miscounts | Always render `≈`; explain in Help; allow disabling approx classes in class menu; log mapping mode. |
| ByteTrack ID swap / loss | Tracking confusion | Documented limitation; epoch-tagged UID only prevents stats collisions; id switch handled gracefully with trails/expiry. |
| Camera unavailable on demo machine | Cannot start | Prominent `Use demo clip` fallback in idle and error overlays; bundled looping clip. |
| Demo clip missing after cleanup | Tests/demo fail | M1 task to re-download CC BY 4.0 clip and add attribution; tests reference the local file. |
| PySide6/Wayland capture quirks | UI verification issues | `scripts/ui_check.py` uses real display + `widget.grab().save()` known to work on this machine. |
| Model loading slow / errors | Startup friction | Lazy load with "Starting session…" overlay; validation before load; friendly error + recovery actions; single load reused across sessions. |

---

## 14. Future roadmap (after v0.1 acceptance only)

1. **v0.2 — Custom model support (highest value):** allow adding one extra
   YOLO model with a mapping manifest (model labels → canonical IDs), merge its
   detections before tracking, show coverage badges. Train first custom batch
   for high-priority unsupported classes (e.g. Stone/Rock, Keys, Coin, Pencil)
   with properly licensed data and held-out validation; add only after measured
   precision/recall is acceptable. No accuracy promise before validation.
2. **Optional extras, only if requested:** virtual line crossing counts,
   snapshot button, session JSON/CSV export, exhibition layout.
3. **Never without explicit approval:** appearance re-ID, multi-camera,
   cloud/remote features, training inside the app.

---

## 15. Open decisions to confirm (same as INFO §10)

1. Counting = live visible objects (+ per-class + session unique tracks), with
   virtual-line counting deferred? *(Default yes.)*
2. Enable the 4 approximate proxies by default with `≈` labels? *(Default yes.)*
3. Keep overlapping classes separate (Cup vs Mug, Stone vs Rock, Book vs
   Notebook, …) and document which proxy wins? *(Default yes.)*
4. Re-add the same Intel CC BY 4.0 demo clip? *(Default yes.)*
5. Single compact settings panel (no tabs/pages)? *(Default yes.)*
6. Plan custom training after v0.1? *(Default yes, no training now.)*

*End of DESIGN.md.*
