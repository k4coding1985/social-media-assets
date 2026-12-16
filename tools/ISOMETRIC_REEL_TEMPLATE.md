# Isometric Reel template (`"template": "isometric"`)

Added **Wed 16 Dec 2026** after the user asked: "Change reels template to isometric template".
It brings the isometric look approved on 16 Dec 2026 for long videos (`/workspace/k4a/TEMPLATE_ISOMETRIC.md`, engine `/workspace/k4a/iso.py`)
to the vertical Reels. It is a **mode of the same renderer** (`render_2d_reel.py`), so everything in `TWO_D_REEL_TEMPLATE.md` still applies:
1080x1920, 30 fps, hook scene first (no topic card), voice from 0.0 s, Chatterbox `ref_am_michael` only, no music, no photos,
K4Coding Academy badge top-right on every frame, word-highlighted captions, terminal tutorial segment (broken → error → fix → success),
A/B question, end card FOLLOW FOR #N+1 @K4CODING, Instagram + facebook variants, same QA.
Without the `template` key (or with `"2d"`) the renderer is byte-identical to the 2D template (checked 16 Dec: 21 preview frames + cover identical).

What changes in isometric mode:
- Every explainer scene and the end card show an **isometric 3D-style vector scene** (`tools/iso_scenes.py`: a copy of the long-video `iso.py`
  builders plus an auto-fit adapter for portrait panels) instead of a flat 2D card. The question scene may have one or none.
- Scene backgrounds become a deep navy gradient tinted by the scene `bg` colour; the iso stage floats with a soft glow (no card).
- The cover uses the iso scene too. The credits line says "isometric vector scenes drawn in PIL".
- The renderer refuses an isometric spec whose scene/end scenes lack an `iso` illustration.

## Spec keys (only the differences from a 2D terminal spec)

Full example: `tools/examples/iso-terminal-example.json` (Backend Basics #20 path-join leak, isometric version; QA ALL OK 16 Dec 2026).

```jsonc
{
  "slug": "...", "template": "isometric",                // <- the switch
  "scenes": [
    {"id": "hook", "tags": ["THE BUG"], "headline": "Your server leaked a file", "sub": "...",
     "illustration": {"type": "iso", "scene": "datacenter", "fail_at": 0.3, "banner": ["FILE LEAKED", 0.2], "svc": "serve.py"},
     "voice": "..."},
    {"id": "why", "illustration": {"type": "iso", "scene": "layers",
       "items": [["uploads/", "cyan"], ["os.path.join", "violet"], ["/etc/passwd", "red"]], "bad_idx": 0, "fail_at": 0.9},
     "code": {...}, "voice": "..."},
    {"id": "bait", "type": "question", "illustration": {"type": "iso", "scene": "compare", "left": [...], "right": [...]}, "voice": "..."},  // optional
    {"id": "follow", "type": "end", "illustration": {"...same as hook = seamless loop"}, "voice": "Follow K four coding for part N."}
  ],
  "terminal": {...unchanged...},
  "cover_illustration": {"...iso, usually the hook scene"}
}
```

- `illustration.type` = `"iso"`, `illustration.scene` = an iso scene type below; all other keys are that scene's params.
  JSON lists are fine where the engine wants tuples (`names`, `banner`, `status`, `left`, `right`, `nodes`, `stages`, `items`).
- **Timing params are seconds from the scene start.** State model: normal → `fail_at` (red, X marks, blocked packets) → `fix_at` (green, FIXED pill).
- **Hook = error on frame 0:** the first scene is drawn from scene time 2.0 s at frame 0, so give the hook `fail_at` (or `crash_at`/`drop_at`)
  ≤ 1.5 and any `banner` time ≤ 1.5; the first frame then shows the red/failed state under the big headline.
- Optional: `zoom` (fixed scale factor, skips auto-fit), `dx`/`dy` (pixel nudge). Normally leave them out: the adapter measures the real pixels
  (labels, banners, dashboards) and fits the scene into its panel (1040x800; 1000x420 with a code card; 960x560 end; 900x440 question).
- Keep labels short (≤ 14 characters). Wide scenes (pipeline/compare with many items) shrink in portrait; `compare` in the question scene is small, so
  prefer no illustration or a simple scene there.
- Vary scene types: hook and end use the same scene (loop), the "why" scene a different type.

## Iso scene types (`iso_scenes.ISO_TYPES`)

| scene | shows | key params |
|---|---|---|
| datacenter | users → load balancer → servers → database, packets, blinking LEDs | fail_at, fix_at, banner=[text, at], svc |
| cluster | Kubernetes nodes + 6 pods | crash_at, fix_at, svc, status |
| metric | 3D bar chart | drop_at, fix_at, metric, delta |
| pipeline | left-to-right chain of nodes | nodes=[[kind,label,color]...], fail_idx, fail_at, fix_at, fail_label, gap |
| api | client → gateway → service → DB with response packets + status pill | nodes (opt), fail_idx, fail_at, fix_at, status=["200 OK","500 ERROR"] |
| cicd | CI/CD stages with artifacts | stages=[[label,kind]...] (kinds git, gear, check, shield, arrow), fail_idx, fail_at, fix_at |
| network | VPC, subnets, firewall | mode "block"/"breach", labels {...}, fail_at, fix_at |
| storage | PVC/disks filling up | start_fill, full_fill, fixed_fill, disk, fail_at, fix_at |
| dashboard | monitoring board with live graph + alert bell | title, threshold, peak, big, unit, service, fail_at, fix_at |
| git | main + feature branch, commits, merge/conflict | names=[main, feature], merge, fail_at (conflict), fix_at |
| regions | cloud regions, failover | regions=[...], primary, failover, fail_at, fix_at |
| pager | alert → alertmanager → on-call → escalation | source, oncall, fail_at, escalate_at, fix_at |
| layers | 3–5 stacked layers | items=[[label,color]...], bad_idx, fail_at, fix_at |
| compare | two approaches side by side, 3 items each | left=[title,color,[a,b,c]], right=[title,color,[a,b,c]] |

pipeline node kinds: user, lb, server, db, cache, pod, gateway, shield, build, firewall, disk, cloud, pager. Colours: red, green, amber, cyan, violet.

### Which scenes per topic kind
- **Git**: `git` (lost commits, conflicts, force push: fail_at = conflict/overwrite), `cicd` (push → build → deploy breaks), `compare` (A vs B command).
- **SQL**: `api` with fail_idx on the DB node (wrong rows, wiped table), `layers` (table → query → result, bad_idx on the wrong step),
  `metric` (rows/balances drop: drop_at, delta "-100%"), `storage` (data loss / disk full).
- **JavaScript**: `api` (browser → API → DB, status 200 vs wrong value), `layers` (input → parse → value, bad step red),
  `metric` (wrong money: delta "₹1 not ₹1,299"), `pipeline` (cart → checkout → payment).
- **bash / Linux / Python backend**: `datacenter` (site down, server leaked a file: banner), `storage` (rm -rf, files wiped, disk full),
  `pipeline` (script → server → disk), `dashboard` / `pager` (load, alerts), `network` (secrets/ports exposed: mode "breach").
- **HTTP / caching**: `api` (status pills), `pipeline` with a `cache` or `cloud` node (stale cache: fail_idx on the cache),
  `regions` (CDN/failover), `network` (blocked/open firewall).
- Kubernetes/DevOps: `cluster`, `cicd`, `dashboard`, `pager`.

## Routine steps (isometric Reel)

1. Topic, facts, real terminal output, captions, posting: exactly as in `TWO_D_REEL_TEMPLATE.md` (rules unchanged).
2. Copy `tools/examples/iso-terminal-example.json` to the work folder, keep `"template": "isometric"`, write the scenes, pick iso scenes from the
   table above (hook = failure state at frame 0; end = same as hook), keep the `terminal` block and the facebook variant.
3. Layout check (~10 s, no TTS), look at the PNGs:
   `$CB tools/render_2d_reel.py WORK/spec.json --out-dir WORK/out --preview-only --fake-tts`
4. Full render + QA: `K4_LOCK_WAIT=5400 tools/run_2d_reel.sh WORK/spec.json WORK/out` → must end `ALL OK` with both `.qa.json` PASS true.
   For a line in `lines_to_redo`, set a new `seed` on that scene/beat and rerun.
5. Post as before (posts/ names, topics.log line ending `ISO` instead of `2D`, Buffer IG reel + FB reel by raw URL).

QA: the same `qa_2d_reel.py` checks run unchanged (size, audio, digital-silence pauses = no music, per-line Whisper match, badge on every frame,
terminal segment/wrap/layout/frames, no "illustrative", no photos). The no-photo engine scan now also covers `iso_scenes.py` and `iso_base.py`
(they open no image files; the badge is still the only `Image.open`). No check was loosened.

## Timing (8-core CPU box, shared with other renders)

Test 16 Dec 2026 (31.2 s IG / 32.0 s FB): video ≈ **27 s per variant** (iso panel adds ≈ 0.03–0.05 s per frame over 2D); Chatterbox ≈ 2–3x real time
for uncached lines (IG 175 s while another heavy render was running; FB 0 s from cache); QA ≈ 15 s each. Whole `run_2d_reel.sh` ≈ **5.5 min**
with cold TTS under load (about 3 min on an idle box). Panel auto-fit: ≈ 0.2–0.5 s per scene at start-up.

## Files
- `tools/iso_scenes.py`: isometric builders copied from `/workspace/k4a/iso.py` (16 Dec) + `IsoPanel` adapter (probe fit, padded overlays).
- `tools/iso_base.py`: helper subset of `lib2d_base.py` (fonts from tools/fonts, no K2D_DIR).
- `tools/render_2d_reel.py`: `template` key, `iso` illustration type, iso background/cover; the 2D path is untouched.
- `tools/examples/iso-terminal-example.json`: example spec. Test render + stills: `/workspace/iso-reel-preview/` (not posted).
- To pick up later improvements to the long-video engine, re-copy `/workspace/k4a/iso.py` over the top part of `iso_scenes.py` (everything above the
  "Reel adapter" banner; change `from lib2d_base import *` to `from iso_base import *`), then rerun the example + QA.
