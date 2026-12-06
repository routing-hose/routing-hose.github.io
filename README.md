# R-HDLO research website

Static project page at https://routing-hose.github.io/, published by GitHub Pages from `main`.

The page presents the supplied manuscript's main results, two physical demonstrations from the corrected `R-HDLO_supplemental.key`, and one recorded simulation example for each of G1–G4. A short method section and paper/citation links complete the page. The ImPress project page informed the visual hierarchy; the layout and implementation are original.

## Local preview and verification

```bash
python3 -m http.server 8765
python scripts/verify_site.py --url http://localhost:8765
```

The verifier requires Playwright and Chrome. It checks local links and media hashes, decodes the beginning and outcome of all six demonstrations, checks keyboard disclosures and citation copying, verifies reduced-motion and visibility behavior, and checks responsive layouts at 1440, 768, 390, and 320 pixels.

## Active files

- `index.html`: focused research narrative, six demonstrations, headline results, and citation.
- `assets/css/project.css`: responsive layout and typography.
- `assets/js/project.js`: lazy media loading, background playback, visibility pausing, and citation copying. No framework or Three.js is loaded by the page.
- `assets/videos/selected/`, `assets/img/selected/`: camera-only physical edits, a decorative simulation montage, and posters.
- `assets/videos/gallery/`: four existing AVBD task videos selected by the page.
- `assets/data/selected-media.json`: sources, checksums, crop coordinates, and playback changes.
- `assets/data/routing-results.csv`: the unchanged manuscript Table III transcription.
- `assets/paper/r-hdlo.pdf`: the supplied manuscript, unchanged.

Historical media, render tools, and viewer code remain in the repository for reproducibility but are not loaded by the landing page.

## Rebuild selected media

```bash
python scripts/build_selected_media.py --keynote-data /path/to/extracted/Keynote/Data
```

The thin-hose camera view comes from `mppi_run_visualization (1)-4904.mp4`, from 15.5 seconds to the end, at 8× source-video speed. This retains the full routing progression instead of the shorter `task2-5712.mp4` excerpt, which ends before the final shape. The corrugated-hose camera view comes from `run1-5657.mp4` with the supplied edited timing. Neither includes the reconstructed Blender panel. Crop and speed changes are recorded in the manifest and labeled on the page.

The four simulation videos are earlier recorded AVBD examples, not newly measured paper trials. The montage keeps their existing playback speed and holds shorter clips on their last frame. Arms visualize kinematic gripper motion; native hose replay is used where it matches recorded states within 2 mm, with interpolation otherwise. Never present illustrative motion as a new dynamics experiment.

Quantitative headline results come from the supplied manuscript, not from counting the selected videos. Keep raw logs, frames, decks, and large render masters outside this repository.
