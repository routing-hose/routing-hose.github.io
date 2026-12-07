# R-HDLO research website

Static project page at https://routing-hose.github.io/, published by GitHub Pages from `main`.

The page presents the supplied manuscript's main results, two physical demonstrations from the corrected `R-HDLO_supplemental.key`, and one recorded simulation example for each of G1–G4. Simulation and physical routing share one comparison area and one six-choice player. Tables I–III are summarized with charts and expandable detailed tables; the method overview and physical setup figure complete the research presentation. The author section includes all three institution wordmarks. The ImPress project page informed the visual hierarchy; the layout and implementation are original.

## Local preview and verification

```bash
python -m RangeHTTPServer 8766
python scripts/verify_site.py --url http://localhost:8766
```

The preview command requires `rangehttpserver`; HTTP range support allows video seeking, as on GitHub Pages. The verifier requires Playwright and Chrome. It checks local links and media hashes, decodes the beginning and outcome of all six choices, compares chart/table values with the manuscript transcriptions, checks keyboard disclosures and citation copying, verifies logo loading, reduced-motion behavior, mobile video variants and position-preserving resizing, and checks responsive layouts at 1440, 768, 390, and 320 pixels.

## Active files

- `index.html`: research narrative, common routing comparison/viewer, prediction and adaptation results, setup, and citation.
- `assets/css/project.css`: responsive layout and typography.
- `assets/js/project.js`: lazy media loading, background playback, visibility pausing, and citation copying. No framework or Three.js is loaded by the page.
- `assets/videos/selected/`, `assets/img/selected/`: synchronized planning/camera pairs, mobile stacked variants, a decorative simulation montage, and posters.
- `assets/videos/gallery/`: four existing AVBD task videos selected by the page.
- `assets/data/rollout-choices.json`: six player options and responsive video sources.
- `assets/data/paper-results.json`: Tables I–II and planning-time values.
- `assets/data/affiliation-logos.json`: the original wordmark sources; downloaded artwork is unchanged.
- `assets/data/selected-media.json`: sources, checksums, crop coordinates, and playback changes.
- `assets/data/routing-results.csv`: the unchanged manuscript Table III transcription.
- `assets/paper/r-hdlo.pdf`: the supplied manuscript, unchanged.

Historical media, render tools, and viewer code remain in the repository for reproducibility but are not loaded by the landing page.

## Rebuild selected media

```bash
python scripts/build_selected_media.py --keynote-data /path/to/extracted/Keynote/Data
```

The thin-hose pair comes from `mppi_run_visualization (1)-4904.mp4`, from 15.5 seconds to the end. The corrugated-hose pair comes from the full `mppi_run_visualization-4665.mp4`, including six probing interactions and four routing moves. Both play at 2× source-video speed and retain planning intervals, candidate ghost arms, selected forecasts, and synchronized physical camera footage. These are existing recorded planning visualizations, not newly synthesized predictions.

Desktop videos place planning on the left and physical footage on the right. At widths up to 600 px, a frame-synchronized mobile encode stacks planning above the camera view. Resizing across this breakpoint preserves playback time and pause state. The six task choices share one player. `--physical-only` rebuilds just the paired physical assets, leaving the simulation montage untouched.

The four simulation videos are earlier recorded AVBD examples, not newly measured paper trials. The montage keeps their existing playback speed and holds shorter clips on their last frame. Arms visualize kinematic gripper motion; native hose replay is used where it matches recorded states within 2 mm, with interpolation otherwise. Never present illustrative motion as a new dynamics experiment.

Quantitative headline results come from the supplied manuscript, not from counting the selected videos. Keep raw logs, frames, decks, and large render masters outside this repository.
