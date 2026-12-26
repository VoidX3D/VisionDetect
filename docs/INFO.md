# VisionTrack AI — Product Information & Requirements

**Status:** Draft v0.1 for review · **Date:** 2026-12-26
**Scope of this document:** what we are building, for whom, and what "done" means.
Technical design lives in [DESIGN.md](DESIGN.md); the class matrix lives in
[CLASSES.md](CLASSES.md).

---

## 1. Product summary

**VisionTrack AI** is a small, local desktop application that watches a live
camera or video file, detects everyday objects, gives each detected object a
persistent tracking ID, draws its recent motion trail and direction, counts what
is visible, and reports live speed and inference statistics.

It runs entirely on the local machine (CPU is enough; no cloud, accounts or
internet connection at runtime) and is meant to be started, demonstrated and
understood in under a minute.

**One-sentence pitch:** *Point a webcam at a desk or room and see everyday
objects detected, tracked and counted in real time — honestly showing what the
model can and cannot recognise.*

### Why rebuild instead of continuing v1

The first version accumulated too many surfaces (exhibition mode, analytics
sidebar, charts, CSV/JSON export, recording, line-crossing, multi-page settings)
before the core detection experience was right. v0.1 deliberately does **one
thing well**: real-time detection + tracking + trails + direction + counting +
confidence + live stats, with a minimal interface and a clear class taxonomy.
Everything else is deferred until the core is solid.

---

## 2. Users and scenarios

| User | Need |
|---|---|
| **Exhibition / demo operator** (primary) | Start the app, point a camera at a table or room, and explain detection vs tracking with a clean readable screen. Reset between visitors without restarting. |
| **Student / hobbyist** | Run a local object detector on a laptop without a GPU or cloud account; understand confidence, IDs, FPS and latency. |
| **Developer extending classes later** | A stable canonical class list and model-mapping layer so custom-trained classes can be added without rewriting tracking or UI. |

**Primary scenario — desk demo:** a laptop webcam points at a desk containing a
person, phone, laptop, bottle, cup, book, backpack, chair. The app opens,
starts with one click, labels and tracks them, trails show movement, counts stay
honest, and stats are visible. Missing camera offers a one-click demo clip.

---

## 3. Goals

| ID | Goal |
|---|---|
| G1 | Real-time detection on CPU at a usable interactive rate (**≈5–9 FPS** for the demo scene at default settings on the target laptop). |
| G2 | Stable, readable tracking IDs and motion trails that make it obvious the app is *tracking*, not just drawing boxes. |
| G3 | Honest results: no simulated detections, no fake stats, no claim that an unsupported class is detected. |
| G4 | A clean, focused single-window interface that a first-time viewer understands without training. |
| G5 | A codebase and class taxonomy that can be extended with custom-trained models for the remaining target classes. |

### Non-goals for v0.1 (explicitly out of scope)

- Exhibition / full-screen presentation mode, split-view, help slides.
- Analytics sidebar, sparklines, charts, event log, CSV/JSON export.
- Video recording, snapshot gallery, audio.
- Virtual line-crossing counters or zone/heatmap analytics.
- Multi-page settings dialog, theme switching, plugin system.
- Training custom models or shipping a custom-trained "stone" model (planned
  as a later phase; see [CLASSES.md](CLASSES.md) and [DESIGN.md](DESIGN.md)).
- Cloud sync, remote streaming, accounts, databases, packaging/installers.
- Tracking identity across long occlusions (no appearance re-identification).

> Any item above can be reconsidered later, but only after v0.1 acceptance
> criteria pass. Scope creep is the main risk this rebuild is designed to avoid.

---

## 4. Target class taxonomy

The full target list supplied by the user has **120 raw entries** across seven
categories. Two names appear twice:

- **Calculator** — Electronics and School & Office Supplies → one canonical class.
- **Water bottle** — Household Objects and Food & Drink → one canonical class.

This gives **118 unique canonical classes**. Stable `snake_case` IDs and display
names, duplicate resolution and the complete COCO coverage matrix are defined
in [CLASSES.md](CLASSES.md).

### Coverage reality check

The bundled pretrained YOLO11n weights recognise the 80 COCO classes — not an
open-ended vocabulary. Mapping those to the 118 targets gives:

| Category | Canonical classes | Direct COCO | Approx. COCO | Needs custom model |
|---|---:|---:|---:|---:|
| People & Personal Items | 15 | 4 | 0 | 11 |
| Electronics | 17 | 5 | 1 | 11 |
| School & Office Supplies | 17 | 2 | 0 | 15 |
| Household Objects | 30 | 9 | 2 | 19 |
| Food & Drink | 14 | 4 | 0 | 10 |
| Toys & Sports Equipment | 11 | 1 | 1 | 9 |
| Nature & Miscellaneous | 14 | 1 | 0 | 13 |
| **Total** | **118** | **26** | **4** | **88** |

- **30 of 118 classes (25.4%)** can be shown today using pretrained weights.
- **26 are Direct** mappings (COCO label matches the target; display name renamed).
- **4 are Approximate proxies** and are always labelled as approximate:
  - `bottle` → **Water bottle (approx.)**
  - `wine glass` → **Glass (approx.)**
  - `tv` → **Monitor (approx.)**
  - `tennis racket` → **Badminton racket (approx.)**
- **88 classes (74.6%) require custom-trained models** — including *stone,
  rock, keys, coins, pencils, erasers, wallet, watch, shoes, clothing,
  calculator, tablet, most foods and all but one toy/sport item*. These classes
  must never be claimed as detected by the pretrained model.

The user's caveat is a core product requirement: *"Begin with pretrained classes
and add custom training for unsupported objects."* v0.1 ships the 30 usable
classes and a taxonomy ready for custom models; it does not train models.

---

## 5. Core features (v0.1)

The six features below are the whole product. Each has testable acceptance
criteria.

### F1 — Real-time object detection
- Run YOLO11n locally on a webcam or video file; draw bounded boxes on each
  frame for **only** target classes with a pretrained mapping (30 classes).
- Raw COCO classes outside the mapping (airplane, animals, vehicles, food not
  on the target list — anything not mapped) are filtered **before** tracking so
  they never appear as boxes, counts or IDs.
- Boxes are clamped to the frame; tiny/out-of-bounds detections are ignored.
- **Acceptance:** on the demo clip/desk scene, mapped objects (person, laptop,
  phone, bottle, cup, etc.) are boxed; no non-target COCO class is displayed;
  confidence threshold changes take effect without restarting the app.

### F2 — Unique tracking IDs
- Each tracked object receives a stable numeric ID from ByteTrack via
  Ultralytics, displayed on its label: `ID 7 · Laptop 91%`.
- A track remains visible while detected or briefly lost within the forget
  window; lost tracks are not drawn as active boxes.
- IDs are never reused for a different object within one session; after a
  tracker reset, new IDs continue from a fresh epoch so cumulative counts do not
  collide.
- **Acceptance:** a moving object keeps one ID across consecutive frames; two
  different objects never show the same ID at the same time.

### F3 — Motion trails and movement direction
- Every visible track draws a fading polyline through its recent centre points,
  bounded by age (default 1.5 s) and point count (default 48); trails disappear
  when a track expires or the store is reset.
- An arrow (shown when speed exceeds a small threshold) points along the
  smoothed velocity; direction is reduced to one of 8 compass directions
  (N, NE, E, SE, S, SW, W, NW) for reading.
- Speed is **image-plane pixels per second** (EMA-smoothed), not real-world
  units; no calibration claim is made.
- Trails and arrows can be toggled off; trail length/thickness are adjustable.
- **Acceptance:** a stationary object has no arrow; moving object gets a trail
  and arrow pointing in its direction of motion; clearing/resetting removes all
  trails.

### F4 — Object counting
- v0.1 defines counting as **live counts** derived only from the current frame:
  - **Objects now:** number of tracked objects visible in the latest frame.
  - **Per-class counts:** visible tracks grouped by canonical class (e.g.
    Person 2 · Laptop 1 · Cup 1).
  - **Unique tracks (session):** cumulative distinct tracking IDs created since
    the session/reset started — labeled as tracks, not unique people/objects.
- Counts update from real detections only; nothing is hard-coded or simulated.
- Reset clears counts, tracks, trails and session IDs without restarting the
  source.
- *Open decision:* if "object counting" must also mean virtual line-crossing
  counts, that is deferred to a later iteration (not v0.1).
- **Acceptance:** counts equal the number of visible tracks in the latest
  processed frame; they drop when objects leave; reset sets them to zero.

### F5 — Detection confidence scores
- Every detection has a confidence score from the model. The label shows it as
  a whole percent (e.g. `87%`), and a visible marker distinguishes approximate
  mappings (e.g. `Glass ≈`).
- Confidence threshold (default 0.35, range 0.10–0.90) and IoU/NMS threshold
  are adjustable in a compact settings panel; changes apply live and restart
  tracking cleanly (new IDs).
- **Acceptance:** lowering the threshold shows more (lower-confidence) boxes;
  label percentage matches the detection's score; approximate classes are
  clearly marked.

### F6 — Live FPS and inference-time statistics
- Display **FPS** measured from processed frames (sliding window) and **average
  inference latency** in milliseconds (detection + tracking step only, rolling
  window). Optionally show input frame size and source FPS (from file metadata).
- Also display processing resolution, model name and device (CPU).
- Never show nominal camera FPS as processing FPS.
- **Acceptance:** FPS ≈ 1000 / average processing interval; turning inference
  resolution up lowers FPS and raises latency; values update continuously and
  reset with a new session.

---

## 6. UX overview (summary — details in DESIGN.md)

Single resizable window, dark graphite theme with cyan accent:

1. **Top bar:** logo/name, source chip, state chip, FPS and latency chips,
   Settings, Help.
2. **Main area:** large live video with overlays (boxes, label pills, trails,
   direction arrows, small HUD). Clear idle and error overlays.
3. **Metrics strip:** four compact tiles — Objects now, Unique tracks, FPS,
   Avg inference — plus current per-class counts as small chips.
4. **Bottom control bar:** Start/Stop, Pause/Resume, Source selector (camera /
   demo clip / video file), overlay toggles (Boxes, Labels, IDs, Trails,
   Arrows), class selector (30 supported classes, grouped by category, with
   `Direct`/`approx.` tags), Reset.
5. **Settings dialog (single compact panel):** model path, confidence, IoU,
   processing resolution (320/416/512/640), forget timeout, trail settings,
   motion threshold, overlay defaults. Validated before applying.

Shortcuts for v0.1: `Space` pause/resume, `Ctrl+R` reset counts, `Ctrl+,`
settings, `F1`/`H` help. Dialogs close with `Esc`. Snapshot, recording and
exhibition shortcuts are out of scope.

---

## 7. Constraints and quality attributes

- **Offline:** no network at runtime; bundled `yolo11n.pt` model; no telemetry.
- **Hardware:** target machine Intel i5-8350U (4 cores / 8 threads), 14 GB RAM,
  CPU-only; UI must stay responsive even when inference takes 100–250 ms.
- **Privacy:** video frames are processed in memory and never leave the machine.
- **Reliability:** camera missing/busy, unreadable video, missing model and
  end-of-video must produce friendly messages and a recovery action; clean
  shutdown releases the camera and joins threads.
- **Simplicity:** target roughly 8–10 small modules plus UI; avoid speculative
  abstractions. Any feature not in section 5 requires explicit approval.
- **Honesty:** metrics definitions are documented and shown in Help; class
  coverage is explicit; unsupported classes are not faked.

---

## 8. Success metrics

| Metric | Target for v0.1 |
|---|---|
| Startup to first annotated frame (warm model) | ≤ 3 s after clicking Start; cold model load ≤ 10 s |
| Processing rate on target laptop, demo scene, imgsz 416 | ≥ 5 FPS (expected 5–9 FPS; 512/640 slower, documented) |
| Inference latency shown matches measured step time | Always; rolling average in ms |
| UI responsiveness | Controls respond within 100 ms; UI paints at ~20–30 Hz |
| Tracking continuity on demo clip | Person/car/bicycle keep stable IDs across consecutive frames; no crash on empty frames |
| Class honesty | Exactly 30 supported mappings; 4 approximate clearly marked; 0 unsupported classes shown |
| Test suite | Unit + headless integration tests pass on CPU; UI smoke script passes on a real display |
| Resource use | Steady-state memory reasonable (target < 1.5 GB RSS), threads shut down cleanly |
| Manual acceptance | All F1–F6 acceptance checks pass on a real webcam AND the demo clip |

---

## 9. Assumptions

1. Python 3.14 virtual environment with Ultralytics, PyTorch (CPU), OpenCV,
   PySide6, Pillow and NumPy is already available (reuse the working `.venv`).
2. A webcam may not always be available (busy/missing) → the app must always
   offer a demo video fallback. The old demo clip is gone from disk and must be
   re-added (CC BY 4.0 Intel sample) or replaced by another licensed clip.
3. Single user, single camera/video source at a time; one app instance.
4. English UI only.
5. YOLO11n at 416 px is the default model/resolution; YOLO11s may be offered as
   an optional slower accuracy preset if it remains simple to support.

---

## 10. Open questions (confirm or accept defaults before coding)

1. **Object counting meaning:** is live visible-object counting (total +
   per-class + session unique tracks) sufficient for v0.1, with directional
   virtual-line counting deferred? *(Default: yes, live counts only.)*
2. **Approximate mappings:** should the 4 proxies (Water bottle, Glass, Monitor,
   Badminton racket) be enabled by default with a clear `≈` tag, or off by
   default? *(Default: enabled with `≈` tag so the demo shows more of the list.)*
3. **Overlapping names:** Cup/Mug, Book/Notebook, Stone/Rock etc. remain separate
   canonical classes; until custom models exist, `cup` reports as **Cup** (not
   Mug) and only `book` is detected. Acceptable? *(Default: yes, documented.)*
4. **Demo clip:** re-download the same CC BY 4.0 Intel clip as the fallback?
   *(Default: yes, credited in assets README.)*
5. **Settings scope:** is one compact settings panel with detection/tracking/
   display options enough? *(Default: yes, no multi-page dialog.)*
6. **Custom-model follow-up:** after v0.1, should we start with a small
   custom-trained model for a first batch (e.g. Stone/Rock, Keys, Coin, Pencil)
   using a properly licensed dataset? *(Default: plan only; decide after v0.1.)*

---

## 11. Glossary

| Term | Meaning |
|---|---|
| **COCO** | Common Objects in Context dataset; the 80 classes the pretrained YOLO11 weights were trained on. |
| **Canonical class** | One of the 118 target entries with a unique ID, display name, and category (see CLASSES.md). |
| **Mapping rule** | Conversion from a raw model class (e.g. `cell phone`) to a canonical class (`mobile_phone`), marked `direct` or `approximate`, or dropped. |
| **Direct / Approx. / Custom** | Coverage status: clean COCO equivalent / closest proxy shown with `≈` / needs a custom-trained model. |
| **Track** | One object instance followed across frames with a numeric ID (ByteTrack). |
| **Visible vs lost** | A track matched in the latest frame vs temporarily unmatched within the forget timeout. |
| **Trail** | Recent path of a track's centre points, bounded by age and point count. |
| **Objects now** | Count of visible tracked objects in the latest processed frame. |
| **Unique tracks** | Count of distinct tracking IDs created this session (not unique real-world objects). |
| **Inference latency** | Wall time of the detection+tracking step for one frame, averaged over a recent window. |

---

*End of INFO.md — review together with CLASSES.md and DESIGN.md before coding.*
