# Recorded planner render assets

`render_recorded_planner.py` draws the existing `assets/data/mppi_*.json` files
with Blender. It does not execute a physics solver or generate new results.

- White hose: recorded settled simulator states, using the source node positions.
- Thin colored hoses: saved model forecasts, selected from the existing viewer data.
- Rose hose: the selected action's forecast.
- Cyan lines: that action's recorded gripper grasp point and commanded waypoints.
- Small rose rings: the source goal's required peg-side landmarks.
- Motion between recorded states: illustrative linear interpolation. It is not a
  physical replay and can pass through geometry between settled states.
- Cameras, lights, board material and collars are presentation choices. No robot
  arms, action outcomes, success rates or quantitative measurements are invented.

Renderer revision `recorded-planner-v2-tracked-camera` frames each moment from
the observed hose, the selected forecast and all pegs. Camera centers and zoom
are smoothed over neighboring frames; this changes only the view, never the
trajectory. The original fixed-wide-camera renders are retained separately as
drafts. Revision is included in the resume-settings guard to avoid mixed frames.

Revision `recorded-planner-v3-static-frame-reuse` retains the same geometry and
camera behavior. Within a job, exact matches of all visible animated curve
coordinates and camera inputs reuse an existing rendered PNG. Lights, static
geometry, materials, render frame number and sampling stay fixed. This avoids
rendering identical holds repeatedly; it does not skip motion or interpolate
additional frames. `--no-frame-cache` disables reuse for comparison. A small
uncached comparison produced identical decoded pixels for consecutive static
frames; PNG file metadata can still differ. Each job records its own revision.

The input metadata identifies these as earlier illustrative episodes. Offline
replans are separate computations from recorded states. The XPBD G1 replay
differs from the recorded selection at zero-based cycles 13 and 14 (displayed
steps 14 and 15); its forecasts at those steps are not paired outcomes.
These examples are not new trials in the latest paper's tables. Each output has `provenance.json` containing its full
input SHA-256, episode, outcome, source paths and render settings. Videos carry
a burned-in interpolation label so their status survives sharing.

## Queue and recovery

Run `render_queue.py --help` for a 10-hour queue. It first produces three 1080p
route previews, then three slower first-decision explanations, followed by
24-second 4K versions at 24 fps and 64 EEVEE samples. These are prioritized ahead of
the longer 4K orbit and overhead masters and 4K first-decision explanations. Jobs are ordered
by usefulness to the page and supplemental edit. The queue stops at its deadline
after the active frame; incomplete frame sequences can be resumed. Completed
movies are never overwritten. A terminal `window_finished` means the authorized
render window ended, not that every queued alternative was completed.

`status.json` records the deadline, active child PID, completed outputs, failures
and progress. Each job has its own log and frame directory. The queue also stops
before starting a new job when free disk space falls below 15 GiB. Its output
directory must be outside the website repository to keep frames and 4K masters
out of Git. Copy only reviewed web encodes and posters into site assets.

Requirements: Python with `bpy` 4.5, NumPy and FFmpeg. Cycles jobs require an
NVIDIA OptiX device and refuse silent CPU fallback. All 4K jobs use EEVEE
through headless OpenGL/EGL; this reduces GPU memory use while retaining the
same source geometry, materials, lights, camera and animation timing. Lighting
and shadows differ between render engines. Every EEVEE job records its engine
and `recorded-planner-v4-eevee` revision; Cycles remains revision v3. Longer route masters retain their full planned durations and 30 fps, with
128 EEVEE samples; long planning views use 192 samples. Original Cycles
profiles and partial checkpoints are preserved locally for later use. The
queue keeps its original deadline when changing rendering profiles.
New queues render compact 4K routes first, then 4K planning close-ups before
longer route views. Alternate overhead views begin with the shorter FEM episode
to favor completed footage within the remaining window. An already-running queue
preserves the job order saved in its status file; changing the script alone does
not reorder that queue.

## Sampling changes with preserved checkpoints

`--initial-samples N --sample-switch-frame F` records a two-stage sampling
schedule: zero-based frames before `F` use `N` samples, and later frames use
`--samples`. Resolution, source geometry, camera and timing use the same profile
for both stages. The frame cache distinguishes sampling counts.

To carry a higher-sample prefix into a new output directory, copy its verified
PNG frames and provide `checkpoint_inheritance.json` with the original source
directory, provenance SHA-256, full original provenance, and an ordered list of
frame names and SHA-256 hashes. The renderer verifies that the source, Blender
version and every render setting except sample count match. It also verifies
the contiguous prefix and PNG checksums before using it. Preserve the original
checkpoint directory. The output provenance embeds this record and the exact
sampling ranges; existing completed movies are not changed.

## Local review catalog

Run `python3 scripts/build_render_catalog.py /path/to/queue --watch` to maintain
`index.html` and `catalog.json` beside the queue. Each finished clip receives a
four-frame contact sheet, FFprobe metadata and a SHA-256 checksum. Incomplete
jobs show their saved frame count. Open the local HTML to review or download
masters; no media is imported into the website or published by this helper.
Metadata checks do not replace full decoding and visual review before import.
