# VisionTrack AI — Target Class Taxonomy & Model Coverage

**Status:** Draft v0.1 for review · **Date:** 2026-12-26
**Related:** [INFO.md](INFO.md) · [DESIGN.md](DESIGN.md)

This document freezes the canonical target classes and states — honestly —
which ones the bundled pretrained YOLO11 weights can detect today.

---

## 1. Canonical rules

- The user's list has **120 raw entries** across seven categories.
- Two names appear in two categories:
  - **Calculator** (Electronics + School & Office Supplies) → canonical class
    `calculator`, filed under **Electronics**.
  - **Water bottle** (Household Objects + Food & Drink) → canonical class
    `water_bottle`, filed under **Household Objects**.
- Result: **118 unique canonical classes**.
- Each class has a stable `snake_case` **ID** (never shown raw in UI), a
  human **Display name**, and exactly one **Category**. IDs are the contract
  used by models, mapping rules, config and tests; display names can be
  polished without breaking anything.

### Category counts

| Category key | Display name | Canonical classes |
|---|---|---:|
| `people` | People & Personal Items | 15 |
| `electronics` | Electronics | 17 |
| `school` | School & Office Supplies | 17 |
| `household` | Household Objects | 30 |
| `food` | Food & Drink | 14 |
| `toys` | Toys & Sports Equipment | 11 |
| `nature` | Nature & Miscellaneous | 14 |
| **Total** | | **118** |

---

## 2. Coverage status definitions

| Status | Meaning | UI treatment |
|---|---|---|
| **Direct** | A COCO class matches the target object well; only the display label is renamed (e.g. COCO `cell phone` → **Mobile phone**). | Normal label and class chip. |
| **Approx** | Closest COCO class used as a visible proxy for a nearby concept. It may fire on visually similar non-target objects and cannot claim precision. | Always marked `≈` in label/class list (e.g. `Glass ≈`), explained in Help. |
| **Custom** | No usable COCO class exists (or COCO cannot separate the target). Not detected in v0.1. Requires a custom-trained model mapped to this canonical ID. | Shown in the taxonomy as "needs custom model"; never produces boxes or counts. |

### Coverage summary

| Category | Total | Direct | Approx | Custom |
|---|---:|---:|---:|---:|
| People & Personal Items | 15 | 4 | 0 | 11 |
| Electronics | 17 | 5 | 1 | 11 |
| School & Office Supplies | 17 | 2 | 0 | 15 |
| Household Objects | 30 | 9 | 2 | 19 |
| Food & Drink | 14 | 4 | 0 | 10 |
| Toys & Sports Equipment | 11 | 1 | 1 | 9 |
| Nature & Miscellaneous | 14 | 1 | 0 | 13 |
| **Total** | **118** | **26** | **4** | **88** |

**30 of 118 classes (25.4%)** are supported by the bundled pretrained model.
**88 of 118 (74.6%) need custom training.**

---

## 3. Mapping from pretrained COCO-80 (30 rules)

The bundled `yolo11n.pt` outputs COCO class IDs 0–79. The detector converts
each raw class ID through this fixed mapping. **Only IDs listed below survive
filtering** — every other COCO class (airplane, animals, vehicles, food not on
the target list, etc.) is dropped before tracking.

| COCO ID | COCO label | → Canonical ID | Display name | Status | Note |
|---:|---|---|---|---|---|
| 0 | person | `person` | Person | Direct | |
| 24 | backpack | `backpack` | Backpack | Direct | |
| 25 | umbrella | `umbrella` | Umbrella | Direct | |
| 26 | handbag | `handbag` | Handbag | Direct | |
| 38 | tennis racket | `badminton_racket` | Badminton racket | Approx | Racket silhouette; may also fire on tennis/squash rackets. |
| 39 | bottle | `water_bottle` | Water bottle | Approx | Also fires on other bottles; not specific to water bottles. |
| 40 | wine glass | `glass` | Glass | Approx | Recognises stemmed wine glasses, not every drinking glass. |
| 41 | cup | `cup` | Cup | Direct | Includes mugs and cups; cannot separate `mug`. |
| 42 | fork | `fork` | Fork | Direct | |
| 43 | knife | `knife` | Knife | Direct | |
| 44 | spoon | `spoon` | Spoon | Direct | |
| 45 | bowl | `bowl` | Bowl | Direct | |
| 46 | banana | `banana` | Banana | Direct | |
| 47 | apple | `apple` | Apple | Direct | |
| 48 | sandwich | `sandwich` | Sandwich | Direct | |
| 49 | orange | `orange` | Orange | Direct | |
| 56 | chair | `chair` | Chair | Direct | |
| 57 | couch | `sofa` | Sofa | Direct | |
| 58 | potted plant | `plant` | Plant | Direct | Potted plants only; loose plants/leaves are not covered. |
| 60 | dining table | `table` | Table | Direct | Dining tables only; desks may be missed. |
| 62 | tv | `monitor` | Monitor | Approx | Also fires on TVs and screens; `desktop_computer` stays unsupported. |
| 63 | laptop | `laptop` | Laptop | Direct | |
| 64 | mouse | `mouse` | Mouse | Direct | Computer mouse only. |
| 65 | remote | `remote_control` | Remote control | Direct | |
| 66 | keyboard | `keyboard` | Keyboard | Direct | |
| 67 | cell phone | `mobile_phone` | Mobile phone | Direct | Small objects benefit from higher processing resolution. |
| 73 | book | `book` | Book | Direct | Cannot separate `notebook`. |
| 74 | clock | `clock` | Clock | Direct | |
| 76 | scissors | `scissors` | Scissors | Direct | |
| 77 | teddy bear | `teddy_bear` | Teddy bear | Direct | |

### Explicit non-mappings and semantic gaps

| COCO class | Why it is not mapped |
|---|---|
| `sports ball` (32) | Cannot distinguish Football / Basketball / Tennis ball. Do **not** guess one label for all three; all three are listed as **Custom** in v0.1. |
| `tie` (27), `suitcase` (28) | Not on the target list; `clothing` and `backpack` cover different concepts. |
| `hot dog`, `pizza`, `cake`, `donut`, `carrot`, `broccoli` (and other COCO foods) | Not on the target list. |
| `bird`, `cat`, `dog`, etc. | Not on the target list — no animals are requested. |
| `bicycle`, `car`, `motorcycle`, `bus`, `train`, `truck`, `boat`, `airplane` | Not on the target list. `toy_car` is a separate custom class and must not be faked with `car`. |
| Everything else in COCO-80 | Not in the target taxonomy. |

### Near-duplicate / overlap notes (intentional separate classes)

These pairs/groups stay distinct in the canonical taxonomy because the user
listed both. Pretrained COCO cannot separate most of them; custom training will
need explicit disambiguation examples or a product decision to merge later.

`Cup` / `Mug` · `Water bottle` / `Glass bottle` · `Watch` / `Smartwatch` ·
`Glasses` / `Sunglasses` · `Shoes` / `Slippers` · `Stone` / `Rock` ·
`Book` / `Notebook` · `Pencil` / `Pen` / `Marker` / `Highlighter` ·
`Box` / `Container` / `Basket` · `Football` / `Basketball` / `Tennis ball` ·
`Monitor` (proxy `tv`) vs `Desktop computer` · `Plant` (potted plant) vs
`Flower` / `Leaf`.

**Rule:** never silently rewrite one canonical class into another. If a class
is a proxy, the mapping table marks it `Approx`; otherwise it stays `Custom`.

---

## 4. Full canonical class list (118)

Columns: **#** stable numeric order; **Canonical ID**; **Display name**;
**COCO** source (`—` = none); **Status** (`Direct` / `Approx` / `Custom`).

### 4.1 People & Personal Items (15)

| # | Canonical ID | Display name | COCO | Status | Notes |
|---:|---|---|---|---|---|
| 1 | `person` | Person | 0: person | Direct | |
| 2 | `backpack` | Backpack | 24: backpack | Direct | |
| 3 | `handbag` | Handbag | 26: handbag | Direct | |
| 4 | `wallet` | Wallet | — | Custom | |
| 5 | `keys` | Keys | — | Custom | Small object; requires close-range training data. |
| 6 | `watch` | Watch | — | Custom | |
| 7 | `glasses` | Glasses | — | Custom | Eyeglasses; separate from `sunglasses`. |
| 8 | `sunglasses` | Sunglasses | — | Custom | |
| 9 | `shoes` | Shoes | — | Custom | |
| 10 | `slippers` | Slippers | — | Custom | |
| 11 | `hat` | Hat | — | Custom | |
| 12 | `helmet` | Helmet | — | Custom | |
| 13 | `umbrella` | Umbrella | 25: umbrella | Direct | |
| 14 | `clothing` | Clothing | — | Custom | Generic clothing item; needs clear scope when training. |
| 15 | `belt` | Belt | — | Custom | Small/thin object. |

### 4.2 Electronics (17)

| # | Canonical ID | Display name | COCO | Status | Notes |
|---:|---|---|---|---|---|
| 16 | `mobile_phone` | Mobile phone | 67: cell phone | Direct | |
| 17 | `laptop` | Laptop | 63: laptop | Direct | |
| 18 | `desktop_computer` | Desktop computer | — | Custom | |
| 19 | `monitor` | Monitor | 62: tv | Approx | COCO `tv` also fires on televisions. |
| 20 | `keyboard` | Keyboard | 66: keyboard | Direct | |
| 21 | `mouse` | Mouse | 64: mouse | Direct | |
| 22 | `tablet` | Tablet | — | Custom | |
| 23 | `calculator` | Calculator | — | Custom | Appears in Electronics and School & Office Supplies lists; resolved here. |
| 24 | `headphones` | Headphones | — | Custom | |
| 25 | `earphones` | Earphones | — | Custom | Small object. |
| 26 | `remote_control` | Remote control | 65: remote | Direct | |
| 27 | `camera` | Camera | — | Custom | |
| 28 | `charger` | Charger | — | Custom | |
| 29 | `usb_flash_drive` | USB flash drive | — | Custom | Small object. |
| 30 | `power_bank` | Power bank | — | Custom | |
| 31 | `speaker` | Speaker | — | Custom | |
| 32 | `smartwatch` | Smartwatch | — | Custom | Separate from `watch`. |

### 4.3 School & Office Supplies (17 unique; 18 raw)

| # | Canonical ID | Display name | COCO | Status | Notes |
|---:|---|---|---|---|---|
| 33 | `pencil` | Pencil | — | Custom | Small/thin object. |
| 34 | `pen` | Pen | — | Custom | Small/thin object. |
| 35 | `eraser` | Eraser | — | Custom | Small object. |
| 36 | `ruler` | Ruler | — | Custom | Thin object. |
| 37 | `book` | Book | 73: book | Direct | Cannot separate notebooks with COCO. |
| 38 | `notebook` | Notebook | — | Custom | |
| 39 | `paper` | Paper | — | Custom | Loose sheet(s); define visual scope for training. |
| 40 | `scissors` | Scissors | 76: scissors | Direct | |
| 41 | `marker` | Marker | — | Custom | |
| 42 | `highlighter` | Highlighter | — | Custom | |
| 43 | `pencil_sharpener` | Pencil sharpener | — | Custom | Small object. |
| 44 | `stapler` | Stapler | — | Custom | |
| 45 | `glue_stick` | Glue stick | — | Custom | |
| 46 | `tape_dispenser` | Tape dispenser | — | Custom | |
| 47 | `pencil_case` | Pencil case | — | Custom | |
| 48 | `folder` | Folder | — | Custom | |
| 49 | `paper_clip` | Paper clip | — | Custom | Very small object. |

*Calculator is listed once under Electronics (#23).*

### 4.4 Household Objects (30)

| # | Canonical ID | Display name | COCO | Status | Notes |
|---:|---|---|---|---|---|
| 50 | `water_bottle` | Water bottle | 39: bottle | Approx | Appears in Household and Food & Drink lists; resolved here. |
| 51 | `cup` | Cup | 41: cup | Direct | Includes mugs; `mug` cannot be separated. |
| 52 | `mug` | Mug | — | Custom | |
| 53 | `glass` | Glass | 40: wine glass | Approx | Stemmed wine glasses only. |
| 54 | `plate` | Plate | — | Custom | |
| 55 | `bowl` | Bowl | 45: bowl | Direct | |
| 56 | `spoon` | Spoon | 44: spoon | Direct | |
| 57 | `fork` | Fork | 42: fork | Direct | |
| 58 | `knife` | Knife | 43: knife | Direct | |
| 59 | `cooking_pot` | Cooking pot | — | Custom | |
| 60 | `pan` | Pan | — | Custom | |
| 61 | `kettle` | Kettle | — | Custom | |
| 62 | `bucket` | Bucket | — | Custom | |
| 63 | `broom` | Broom | — | Custom | |
| 64 | `dustbin` | Dustbin | — | Custom | |
| 65 | `tissue_box` | Tissue box | — | Custom | |
| 66 | `towel` | Towel | — | Custom | |
| 67 | `pillow` | Pillow | — | Custom | |
| 68 | `blanket` | Blanket | — | Custom | |
| 69 | `clock` | Clock | 74: clock | Direct | |
| 70 | `lamp` | Lamp | — | Custom | |
| 71 | `fan` | Fan | — | Custom | |
| 72 | `door` | Door | — | Custom | Large structural object; dataset dependent. |
| 73 | `window` | Window | — | Custom | Large structural object; dataset dependent. |
| 74 | `box` | Box | — | Custom | |
| 75 | `container` | Container | — | Custom | Generic container; define scope when training. |
| 76 | `basket` | Basket | — | Custom | |
| 77 | `chair` | Chair | 56: chair | Direct | |
| 78 | `table` | Table | 60: dining table | Direct | Dining tables only; desks may be missed. |
| 79 | `sofa` | Sofa | 57: couch | Direct | |

### 4.5 Food & Drink (14 unique; 15 raw)

| # | Canonical ID | Display name | COCO | Status | Notes |
|---:|---|---|---|---|---|
| 80 | `apple` | Apple | 47: apple | Direct | |
| 81 | `banana` | Banana | 46: banana | Direct | |
| 82 | `orange` | Orange | 49: orange | Direct | |
| 83 | `mango` | Mango | — | Custom | |
| 84 | `bread` | Bread | — | Custom | |
| 85 | `biscuit` | Biscuit | — | Custom | |
| 86 | `chocolate` | Chocolate | — | Custom | |
| 87 | `sandwich` | Sandwich | 48: sandwich | Direct | |
| 88 | `packet_of_snacks` | Packet of snacks | — | Custom | |
| 89 | `juice_carton` | Juice carton | — | Custom | |
| 90 | `egg` | Egg | — | Custom | Small object. |
| 91 | `potato` | Potato | — | Custom | |
| 92 | `tomato` | Tomato | — | Custom | |
| 93 | `onion` | Onion | — | Custom | |

*Water bottle is listed once under Household Objects (#50).*

### 4.6 Toys & Sports Equipment (11)

| # | Canonical ID | Display name | COCO | Status | Notes |
|---:|---|---|---|---|---|
| 94 | `football` | Football | — | Custom | COCO `sports ball` cannot separate ball types. |
| 95 | `basketball` | Basketball | — | Custom | COCO `sports ball` cannot separate ball types. |
| 96 | `tennis_ball` | Tennis ball | — | Custom | COCO `sports ball` cannot separate ball types. |
| 97 | `toy_car` | Toy car | — | Custom | Must not be faked with COCO `car`. |
| 98 | `teddy_bear` | Teddy bear | 77: teddy bear | Direct | |
| 99 | `building_blocks` | Building blocks | — | Custom | |
| 100 | `playing_cards` | Playing cards | — | Custom | |
| 101 | `dice` | Dice | — | Custom | |
| 102 | `badminton_racket` | Badminton racket | 38: tennis racket | Approx | Racket silhouette; may also fire on other rackets. |
| 103 | `shuttlecock` | Shuttlecock | — | Custom | Small object. |
| 104 | `skipping_rope` | Skipping rope | — | Custom | Thin object. |

### 4.7 Nature & Miscellaneous (14)

| # | Canonical ID | Display name | COCO | Status | Notes |
|---:|---|---|---|---|---|
| 105 | `plant` | Plant | 58: potted plant | Direct | Potted plants only. |
| 106 | `flower` | Flower | — | Custom | |
| 107 | `leaf` | Leaf | — | Custom | Small object. |
| 108 | `stone` | Stone | — | Custom | No COCO stone/rock class. |
| 109 | `rock` | Rock | — | Custom | No COCO stone/rock class; separate from `stone`. |
| 110 | `wooden_stick` | Wooden stick | — | Custom | |
| 111 | `rope` | Rope | — | Custom | |
| 112 | `cardboard` | Cardboard | — | Custom | |
| 113 | `plastic_bag` | Plastic bag | — | Custom | |
| 114 | `metal_can` | Metal can | — | Custom | |
| 115 | `glass_bottle` | Glass bottle | — | Custom | COCO `bottle` is used for `water_bottle` proxy, not for this class. |
| 116 | `candle` | Candle | — | Custom | |
| 117 | `battery` | Battery | — | Custom | Small object. |
| 118 | `coin` | Coin | — | Custom | Very small object. |

---

## 5. What is supported now vs later (product view)

| Group | Classes |
|---|---|
| **Available now with pretrained YOLO11n (26 Direct)** | Person, Backpack, Handbag, Umbrella, Mobile phone, Laptop, Keyboard, Mouse, Remote control, Book, Scissors, Cup, Bowl, Spoon, Fork, Knife, Clock, Chair, Table, Sofa, Apple, Banana, Orange, Sandwich, Teddy bear, Plant |
| **Available as clearly-marked approximate proxies (4 Approx)** | Water bottle (≈ bottle), Glass (≈ wine glass), Monitor (≈ tv), Badminton racket (≈ tennis racket) |
| **Not available until a custom model is added (88 Custom)** | All other entries in section 4 — notably Wallet, Keys, Watch, Glasses, Sunglasses, Shoes, Slippers, Hat, Helmet, Clothing, Belt, Desktop computer, Tablet, Calculator, Headphones, Earphones, Camera, Charger, USB flash drive, Power bank, Speaker, Smartwatch, Pencil, Pen, Eraser, Ruler, Notebook, Paper, Marker, Highlighter, Pencil sharpener, Stapler, Glue stick, Tape dispenser, Pencil case, Folder, Paper clip, Mug, Plate, Cooking pot, Pan, Kettle, Bucket, Broom, Dustbin, Tissue box, Towel, Pillow, Blanket, Lamp, Fan, Door, Window, Box, Container, Basket, Mango, Bread, Biscuit, Chocolate, Packet of snacks, Juice carton, Egg, Potato, Tomato, Onion, Football, Basketball, Tennis ball, Toy car, Building blocks, Playing cards, Dice, Shuttlecock, Skipping rope, Flower, Leaf, Stone, Rock, Wooden stick, Rope, Cardboard, Plastic bag, Metal can, Glass bottle, Candle, Battery, Coin |

### Product honesty rules

1. A class with status `Custom` has **zero** detections in v0.1 and is shown as
   "needs custom model", not as an empty checkbox that pretends to work.
2. An `Approx` detection is always marked `≈` in the UI and explained in Help.
3. No fallback guesses: `sports ball` is not displayed as any specific ball;
   `car` is not displayed as `toy_car`; `bottle` is not displayed as
   `glass_bottle`.
4. Help and README link back to this coverage table.

---

## 6. Future custom-model mapping (design contract)

To add classes for the 88 `Custom` entries later, a model can be mapped to
canonical IDs without changing tracking, counting or UI code. Example
conceptual manifest (not implementation yet):

```yaml
# example only — future phase
model: stones_v1.pt
labels: 80-model-classes
mapping:
  - {source: "stone",           target: stone,     mode: direct}
  - {source: "rock",            target: rock,      mode: direct}
  - {source: "pebble",          target: stone,     mode: direct}
  - {source: "person",          target: person,    mode: direct}
  - {source: "cell phone",      target: mobile_phone, mode: direct}
  - {source: "other",           target: null,      mode: drop}
```

- One primary COCO model can be combined with one or more custom models in a
  later phase (extra model runs add latency; CPU budget applies).
- Custom model classes should only be enabled after validation on a held-out
  split; the UI must keep showing coverage status per class.
- Training data must have a license compatible with the intended use; training
  remains outside the runtime app.

*End of CLASSES.md.*
