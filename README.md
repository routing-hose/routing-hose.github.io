# R-HDLO research website

Static project page at https://routing-hose.github.io/, published by GitHub Pages from `main`.

The page opens with the supplied manuscript’s abstract, followed by multi-physics training, interaction-based adaptation, model predictive control, routing demonstrations, and quantitative evaluation. Headings describe the research content directly. Four native simulator clips and short physical probing, planning, and tracking clips explain the individual steps. The physical setup appears beside a live centerline-tracking clip. The author section includes all three institution wordmarks.

Simulation and physical routing share one six-choice viewer and comparison area. Physical choices start with the supplemental author's 28–30 second highlights and offer full planning views. The corrugated-hose full view keeps forecasts visible after execution and includes four decision chapters. Tables I–III remain summarized with charts and expandable detailed tables.

## Local preview and verification

```bash
python -m RangeHTTPServer 8766
python scripts/verify_site.py --url http://localhost:8766
```

The preview command requires `rangehttpserver`; HTTP range support allows video seeking, as on GitHub Pages. The verifier requires Playwright and Chrome. It checks local links and media hashes, decodes all four simulator examples and three method clips, the six task choices, and full physical views; tests chapter seeking; compares chart/table values with the manuscript transcriptions, checks keyboard disclosures and citation copying, verifies logo loading, reduced-motion behavior, mobile video variants and position-preserving resizing, and checks responsive layouts at 1440, 768, 390, and 320 pixels.

## Active files

- `index.html`: research narrative, common routing comparison/viewer, prediction and adaptation results, setup, and citation.
- `assets/css/project.css`: responsive layout and typography.
- `assets/js/project.js`: lazy media loading, highlight/full modes, decision chapters, responsive source switching, visibility pausing, and citation copying. No framework or Three.js is loaded by the page.
- `assets/videos/selected/`, `assets/img/selected/`: synchronized planning/camera pairs, mobile stacked variants, a decorative simulation montage, and posters.
- `assets/videos/gallery/`: four existing AVBD task videos selected by the page.
- `assets/data/rollout-choices.json`: six player options, highlight/full versions, chapters, and responsive sources.
- `assets/videos/story/`, `assets/img/story/`: curated method and physical result excerpts.
- `assets/data/story-media.json`: source hashes, crop/timing changes, and derivative hashes.
- `assets/data/media-review.json`: deck/storage review and the editorial choices behind the page.
- `assets/data/paper-results.json`: Tables I–II and planning-time values.
- `assets/data/affiliation-logos.json`: the original wordmark sources; downloaded artwork is unchanged.
- `assets/data/selected-media.json`: sources, checksums, crop coordinates, and playback changes.
- `assets/data/routing-results.csv`: the latest manuscript Table III transcription.
- `assets/paper/r-hdlo.pdf`: the latest supplied nine-page manuscript, `_arxiv_2027__R_HDLO (4).pdf`, copied byte-for-byte; `assets/data/paper-provenance.json` records its SHA-256.

Historical media, render tools, and viewer code remain in the repository for reproducibility but are not loaded by the landing page.

## Rebuild selected media

```bash
python scripts/build_selected_media.py --keynote-data /path/to/extracted/Keynote/Data
```

The thin-hose pair comes from `mppi_run_visualization (1)-4904.mp4`, from 15.5 seconds to the end. The corrugated-hose pair comes from the full `mppi_run_visualization-4665.mp4`, including six probing interactions and four routing moves. Both play at 2× source-video speed and retain planning intervals, candidate ghost arms, selected forecasts, and synchronized physical camera footage. These are existing recorded planning visualizations, not newly synthesized predictions.

Desktop videos place planning on the left and physical footage on the right. At widths up to 600 px, a frame-synchronized mobile encode stacks planning above the camera view. Resizing across this breakpoint preserves playback time and pause state. The six task choices share one player. `--physical-only` rebuilds just the paired physical assets, leaving the simulation montage untouched.

The four simulation videos are earlier recorded AVBD examples, not newly measured paper trials. The montage keeps their existing playback speed and holds shorter clips on their last frame. Arms visualize kinematic gripper motion; native hose replay is used where it matches recorded states within 2 mm, with interpolation otherwise. Never present illustrative motion as a new dynamics experiment.

Quantitative headline results come from the supplied manuscript, not from counting the selected videos. Keep raw logs, frames, decks, and large render masters outside this repository.

## Rebuild the method story and curated task edits

```bash
python scripts/build_story_media.py --project /path/to/hose-routing
```

This reads the extracted Keynote under `outputs/website_refresh/keynote/archive/Data` and the existing forecast-focused render under `outputs/mppi_real_v5/run_20260917_150620/blender_mind`. The latter may resolve to the storage drive through the project's output symlink. `--resume` reuses completed MP4 files after an interrupted build; omit it when changing edit parameters.

The four-engine montage uses 12-second independent excerpts at source speed. The physical probing excerpt runs at 2× source-video speed and includes the sixth-probe retry. The planning-cost illustration preserves its supplied timing. Short physical highlights preserve the slide-14 edits and remove only black margins. The corrugated full view uses seconds 68.1–204.0 of the storage original at 2× speed, retaining four complete planning/execution/forecast-comparison cycles. Source probe-fit demonstrations are omitted because they are not the held-out adaptation evaluation. Mobile versions stack the same synchronized frames.

The hero uses the previously documented physical-camera excerpts in `assets/data/physical-highlights-provenance.json`. Existing simulator rollouts retain their source provenance; no new simulation success was manufactured for the website.

## Pipeline figure

The visible method overview is an editable SVG diagram with separate offline training and online routing paths. The online path shows state estimation, latent adaptation, learned-dynamics MPPI, robot execution, and observation feedback. A stacked SVG is served below 700 px to keep labels readable. Figure 1 from the manuscript remains available immediately below it.

Regenerate both layouts with `python scripts/build_pipeline_figure.py`. The diagram uses native vector geometry, a locally embedded OFL-licensed Patrick Hand font, and photographic insets from the existing supplemental frames. The insets are observation (`centerline-tracking.jpg`), physical probing (`probing.jpg`), and the four-simulator montage (`four-simulators.jpg`); they are cropped/resized into `assets/img/pipeline/`. Both SVGs embed their font and images so downloads are self-contained. Predictor curves are explanatory geometry, not additional experimental results. The compact illustrated blocks, stage groupings, and feedback-arrow treatment were informed by Figure 2 of https://berkeleyautomation.github.io/agentic-robotics/; the layout and content are specific to R-HDLO.

## Native simulator method videos

The Method section shows four text-free, native 1920×1440 Blender renders from AVBD, XPBD, PhysX, and Genesis FEM captures. Each exposes its own rods, particles, capsules, or deforming mesh; official YAM arms visualize the virtual grasps through bounded inverse kinematics. Names are HTML captions outside the video frames, with shared play, pause, and seek controls. See [the render workflow](scripts/simulators/README.md) and `assets/data/simulator-media.json` for capture settings, source trajectories, and hashes. These qualitative examples do not replace or extend the paper evaluation.

## Slide video

`assets/videos/thin-highlights-slides.mp4` is the 16:9 single-view version: MPPI planning alternates with real-camera manipulation. It preserves the authored 718-frame, 24 fps highlight edit (18 s into the original timeline, then 4× playback). Planning frames are rendered directly at 1920×1080; execution comes from the original 960×540 camera JPEGs, scaled once to fit. The camera source has no extra native resolution to recover. `assets/data/thin-highlights-slides.json` records the frame mapping, sources and checksum. The local rebuild scripts are in `scripts/slides/`; the original website's paired highlights remain unchanged.
