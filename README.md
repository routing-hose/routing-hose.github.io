# R-HDLO research website

Project page for **R-HDLO: Routing Hoses and Tubing Using Learned Predictive Dynamics for Hollow Deformable Linear Objects**, hosted at https://routing-hose.github.io/ through GitHub Pages (`main`, repository root).

The December 2026 refresh uses the supplied manuscript for author order, affiliations, the downloadable PDF and quantitative results. It adds a responsive landing page, a goal-level results explorer, a captioned research overview, and recorded-data Blender visualizations. The visual direction combines readable research exposition with large media panels; the reference websites were used for design inspiration, not copied.

## Run and verify

```bash
python3 -m http.server 8765
# In another terminal, with Playwright installed:
python scripts/verify_site.py --url http://localhost:8765
```

`verify_site.py` checks local assets/anchors, every goal in the results explorer against the full evaluation table, the mobile menu, before/after slider, interactive viewers, clipboard, viewport overflow and browser/network errors. It uses `/usr/bin/google-chrome` by default (`--browser` overrides it). No application build step is required.

## Source layout

- `index.html`: paper narrative, authors, full tables, video sections and citation.
- `assets/css/site.css`: shared styles for the existing interactive components.
- `assets/css/refresh.css`: refreshed layout, typography and responsive styles.
- `assets/js/site.js`: recorded-example galleries, video chapters and comparison slider.
- `assets/js/refresh.js`: manuscript results explorer, video selection, hero controls and citation copy.
- `assets/js/{common,dynamics-explorer,mppi-explorer}.mjs`: Three.js viewers, initialized near the viewport.
- `assets/paper/r-hdlo.pdf`: supplied manuscript, unchanged.
- `assets/data/supplemental.json`: reviewed supplemental and generated clips, with source entry checksums.
- `assets/data/supplemental-sources.json`, `physical-highlights-provenance.json`: supplied simulator/tracking sources, camera crops and highlight edits from the Keynote.
- `assets/data/routing-results.csv`: 45 reported success/cost rows from manuscript Table III.
- `assets/data/overview-provenance.json`: sources, trims and speed changes in the 104-second overview.
- `scripts/build_render_catalog.py`: local review index, contact sheets and SHA-256 metadata for completed renders; `--watch` refreshes until the queue stops.
- `scripts/import_render.py`: validates reviewed renders, adds web previews to the video selector, and attaches optional compact 4K downloads with provenance. Never auto-publishes.
- `scripts/import_keynote_media.py`, `build_physical_highlights.py`: reproducible web encodes from the verified Keynote archive.
- `scripts/build_overview.py`: reproducible captioned edit; needs Pillow and FFmpeg.
- `scripts/render_recorded_planner.py`, `scripts/render_queue.py`: Blender renderer and resumable queue. See [render provenance](scripts/render_provenance.md).

## Evidence and media

Tables I–III and the results explorer report the manuscript’s evaluation. Physical routing covers two hoses and two goals, with 12 trials per learned model per goal. The 62.5% physical average combines 25.0% on G1 and 100.0% on G5. Direct AVBD was evaluated only in simulation.

The videos and interactive viewers use earlier recorded examples and checkpoints. They are qualitative illustrations, not additional trials counted in the tables. In physical split-screen videos, the left panel reconstructs the recorded run in Blender and the right panel is the overhead footage. The G1 operator-stopped example is explicitly unsuccessful. The three-peg rearranged-board example is outside the table’s evaluation.

New planner renders preserve source node positions and forecasts; motion between settled states is illustrative interpolation, not a new physics simulation. Their captions and burned-in labels state this. Each render has a source hash and provenance record. The AVBD G7 example is outside the paper’s G1–G4 goal set.

Keep raw frames, local source decks and large 4K masters outside this repository. Only reviewed web encodes, posters and source/provenance scripts belong in Git.
