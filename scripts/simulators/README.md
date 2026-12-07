# Method simulator examples

These replace the old four-simulator slide montage in the website's **Method** section. They are newly generated qualitative demonstrations, not additional evaluation trials. The renders do not contribute additional measurements to the paper tables. The separate G1–G4 routing examples are unchanged.

Each backend executes a nine-second lift, transverse move, lower, and release sequence with two virtual grasps. We record native states at 60 Hz, then render every second recorded frame at 30 fps and real-time speed. The hose is never temporally interpolated, retimed, or smoothed. Blender draws native AVBD rod capsules, XPBD particles and stretch links, PhysX articulated capsules, and the captured Genesis FEM surface triangulation. Alternating rod colors and fine mesh edges expose the discretization.

Official i2rt YAM arm and linear_4310 gripper meshes visualize the virtual grasps. `yam_visuals.py` reads the repository mounting transforms and evaluates bounded inverse kinematics with NumPy/SciPy; it does not run arm dynamics. The actual gripper pad gap is measured from the tip meshes. The approach and withdrawal are illustrative. Native hose dynamics remain independent of the rendered arms.

The examples share nominal geometry and waypoint displacements. Different formulations map material parameters differently, so these are not a calibrated material-equivalence comparison.

- AVBD: repository `mind-cable-v5/sim/table4_physics.py`, native Newton rod solver.
- XPBD: the same scene builder, with the repository's compliant particle-rope solver.
- PhysX: repository `mind-cable/isaac/dyn_scene.py`, elastic D6 capsule chain, Isaac Sim 5.1.0, 240 Hz.
- FEM: repository `mind-cable/sim_genesis/fem_cable_env.py`, Genesis 1.2.3 implicit volumetric FEM with SAP contact and cross-section constraints.

The original backend implementations are read without edits. Environments and intermediate renders are isolated under `/mnt/storage/uksang/Projects/hose-routing/outputs/website_simulators_v3/`. The separate routing evaluation already running on the machine is untouched.

```bash
# From the hose-routing project root; OUT is a new output directory.
.venv-v5/bin/python website/scripts/simulators/capture_newton.py --repo "$PWD" --out "$OUT" --engine avbd
.venv-v5/bin/python website/scripts/simulators/capture_newton.py --repo "$PWD" --out "$OUT" --engine xpbd --bend .06
"$GENESIS_PYTHON" website/scripts/simulators/capture_fem.py --repo "$PWD" --out "$OUT"
"$ISAAC_PYTHON" website/scripts/simulators/capture_physx.py --repo "$PWD" --out "$OUT"
.venv-rhdlo/bin/python website/scripts/simulators/audit_captures.py "$OUT"

# Repeat the IK and render commands for avbd, xpbd, physx, and fem.
.venv-v5/bin/python website/scripts/simulators/yam_visuals.py \
  --repo "$PWD" --input "$OUT/avbd.npz" --out "$OUT/avbd-yam.npz"
"$BLENDER_PYTHON" website/scripts/simulators/render_examples.py \
  --input "$OUT/avbd.npz" --yam "$OUT/avbd-yam.npz" \
  --out "$OUT/avbd-frames" --width 1920 --renderer eevee
python website/scripts/simulators/publish_assets.py "$OUT"
```

Use `--preview` to inspect five moments before rendering all frames. The published movies are native 1920×1440 renders. Eevee uses 64 samples and ray tracing. The alternative Cycles renderer supports `--samples` (default 24).

`assets/data/simulator-media.json` records output hashes and links to the native trajectories, body orientations / FEM vertices, YAM transforms and IK residuals, capture settings, and render manifests. `audit_captures.py` checks finite states, stretch, motion continuity, and table/peg clearance. The public page keeps the descriptions concise and places simulator names outside the rendered video frames.
