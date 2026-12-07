# Sign Language Augmentation Mini-Pipeline

A modular, reproducible synthetic data generation pipeline built on Blender 5.2 LTS for Sign Language Recognition (SLR) research.

<table align="center">
  <tr>
    <th>View 1</th>
    <th>View 2</th>
  </tr>
  <tr>
    <td><img src="examples/readme1.gif" width="420" /></td>
    <td><img src="examples/readme2.gif" width="420" /></td>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <em>Two viewing angles from the same augmentation.</em>
    </td>
  </tr>
</table>

---

## 0. Basics first

<p>Before jumping to coding, I first leant how Blender actually works by making the signature Donut and Coffee Mug in it. <br>
Located at `/blender_practice/donut.blend`. <br>
Let me know if it looks tasty enough. </p>

## 1. System Architecture

The pipeline separates pure Python logic from Blender-dependent operators, ensuring zero coupling and enabling isolated unit testing:

```
├── pyproject.toml              # Build & package configuration
├── run_pipeline.py             # Top-level Blender execution entrypoint
├── examples/
│   └── wave.json               # Sample keyframed pose definition (Project 3 spec)
├── src/
│   └── augment/
│       ├── __init__.py         # Package exports
│       ├── params.py           # Pure Python: @dataclass Sample & seeded parameter sampling
│       ├── io.py               # Pure Python: CSV labels and JSON pose loading/validation
│       ├── scene.py            # bpy: Empty scene reset, camera tracking, lights, world backdrop
│       ├── animate.py          # bpy: 3-bone kinematic armature, cylinder skin meshes, keyframing
│       ├── render.py           # bpy: Blender 5.2 LTS Workbench video rendering (FFMPEG H.264)
│       └── cli.py              # CLI arg parsing & batch rendering loop
└── tests/
    ├── test_params.py          # Unit tests for parameter sampling & reproducibility
    └── test_io.py              # Unit tests for CSV round-trip & JSON schema validation
```

---

## 2. Randomized Augmentation Dimensions

To prevent recognition models from overfitting to studio artifacts, each sample draws from a deterministic, seeded RNG (`random.Random(seed)`):

| Dimension | Range | Purpose in SLR |
|---|---|---|
| **Camera Orbit** | Azimuth $\pm 0.6 \text{ rad}$, Elevation $1.2\text{--}2.5\text{ m}$ | Simulates signer viewpoint variation and varying camera heights |
| **Lighting** | Energy $2.0\text{--}5.0$, Pitch $30^\circ\text{--}70^\circ$, Yaw $0^\circ\text{--}360^\circ$ | Simulates directional sunlight/studio illumination angles |
| **Backdrop** | Subdued studio colors (RGB) | Prevents model background overfitting |
| **Avatar Scale** | $0.85\text{--}1.15$ ($\pm 15\%$) | Models body morphology and arm length variations across signers |
| **Kinematic Speed** | $0.75\text{--}1.35\times$ | Models signing pace variability (temporal rescaling of keyframes) |

---

## 3. How to Run

### Run Unit Tests (Pure Python, No Blender Needed)

```bash
python3 -m unittest discover tests
```

### Run Pipeline in Blender (Headless)

Execute the pipeline using Blender's Python runtime:

```bash
blender --background --python run_pipeline.py -- --num-samples 5 --seed 42 --out out/dataset
```

If the above command doesn't work, either add its PATH in your terminal config, or instead of `blender`, paste in the path to your Blender executable.

### Command Line Arguments

All arguments are passed after `--`:

| Argument | Default | Description |
|---|---|---|
| `--num-samples`, `-n` | `5` | Number of augmented video samples to generate |
| `--seed`, `-s` | `42` | Master RNG seed for exact reproducibility |
| `--out`, `-o` | `out/dataset` | Destination directory for `.mp4` videos and `labels.csv` |
| `--resolution` | `320x240` | Video output resolution (`WIDTHxHEIGHT`) |
| `--fps` | `24` | Frames per second |
| `--pose-json` | `None` | Path to optional custom pose JSON (e.g. `examples/wave.json`) |
| `--mode` | `wave` | Animation mode: `wave` (FK keyframing) or `ik` (IK target reach + `bpy.ops.nla.bake`) |
| `--label` | `wave` | Semantic gesture class name |

---

## 4. Output Manifest (`labels.csv`)

The pipeline writes a CSV manifest mapping every generated video file to its exact physical generation parameters:

```csv
sample_id,seed,label,video_file,cam_x,cam_y,cam_z,cam_angle_rad,cam_distance,cam_height,light_energy,light_pitch_deg,light_yaw_deg,light_color_r,light_color_g,light_color_b,bg_color_r,bg_color_g,bg_color_b,avatar_scale,speed
0,42,wave,sample_0000.mp4,1.442,-8.0829,1.7513,0.1764,8.2106,1.7513,3.952,43.76,145.22,0.954,0.932,0.911,0.112,0.185,0.241,1.048,0.912
```

---

## 5. Key Blender 5.2 LTS API Details

1. **Video Settings**: In Blender 5.2 LTS, `image_settings.media_type` must be explicitly set to `'VIDEO'` before setting `file_format = 'FFMPEG'`.
2. **Camera Tracking**: The camera looks down local $-Z$ with $+Y$ as up. Vector alignment uses `direction.to_track_quat("-Z", "Y").to_euler()`.
3. **Skin Binding**: Bones are non-renderable. Skin cylinders are bound via an `ARMATURE` modifier and vertex groups matching bone names.
4. **Fast Headless Engine**: `BLENDER_WORKBENCH` with material shading (`scene.display.shading.color_type = "MATERIAL"`) provides sub-second rendering per sample.
