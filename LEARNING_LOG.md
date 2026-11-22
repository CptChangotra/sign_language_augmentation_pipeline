# Learning Log & Conceptual Notes

## Step 1: Scene, Objects, Camera, Light, Headless Render, Seeded RNG, Argparse
- `sys.argv` after `--` with `argparse`: can explain
- `bpy.ops.wm.read_factory_settings(use_empty=True)`: can explain
- `bpy.data` vs `bpy.context` (warehouse vs workbench): can explain
- Object creation and collection linking (`bpy.data.objects.new`, `scene.collection.objects.link`): can explain
- Camera positioning and look-at tracking (`Vector.to_track_quat`): can explain
- Light creation and parameter setup (`type="SUN"`, `energy`): can explain
- Video output setup (Workbench engine, `media_type`, ffmpeg): can explain
- Headless execution and seeded RNG reproducibility: can explain

## Step 2: Armature, Edit Bones vs Pose Bones, Keyframes, Skin Meshes
- Three-tier bone lifecycle (`edit_bones` in EDIT mode -> `bones` rest pose -> `arm.pose.bones` animated): can explain
- Bone parenting and connection (`fore.parent = upper`, `use_connect = True`): can explain
- Keyframe insertion on PoseBones (`pb.keyframe_insert(data_path="rotation_euler", frame=f)`): can explain
- Vertex groups mapping to bone names: can explain (Bones are invisible to cameras; vertex group name MUST match bone name for modifier deformation)
- Armature modifier skinning (`mod.type = 'ARMATURE'`, `mod.object = arm`): can explain
- Material assignment for Workbench view (`diffuse_color`): can explain

## Step 3: Pose from JSON (Data-Driven Animation)
- Decoupled JSON parser and schema validator in pure Python (`load_pose_json`): can explain
- Rescaling frame timing to simulate signing speed (`scaled_f = 1 + (f - 1) / speed`): can explain
- Multi-bone pose application to `pose.bones`: can explain

## Step 4: Mini Augmentation Pipeline Architecture (Project 5)
- Separation of concerns: Pure Python (`params.py`, `io.py`) vs Blender Engine (`scene.py`, `animate.py`, `render.py`): can explain
- Seeded parameter sampling (`random.Random(seed)` with `Sample` dataclass): can explain
- Camera viewpoint variation via spherical-to-Cartesian orbit (`cam_x, cam_y, cam_z`): can explain
- Sunlight randomization (intensity, pitch, yaw, spectral tint): can explain
- World backdrop randomization via shader node tree (`Background` node): can explain
- Avatar morphology variation via uniform armature scale: can explain
- Ground-truth metadata export (`labels.csv` with 21 tracked columns): can explain
- Blender 5.2 LTS video encoding (`media_type = 'VIDEO'` + `FFMPEG` H.264): can explain

