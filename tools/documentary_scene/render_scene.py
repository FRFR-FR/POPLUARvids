#!/usr/bin/env python3
"""Five-second faceless documentary scene, assembled only from imported licensed assets.

Permitted authored work: set assembly, camera/light placement, material recolouring of the
imported blank mannequin, and animation/keyframing. No procedural mesh creation is used.
"""
from __future__ import annotations
import json, math, re
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
ASSET_ROOT = ROOT / "assets" / "imported" / "fern_documentary"
ANIM_ROOT = ASSET_ROOT / "kinemiq_cc0"
OUT_DIR = ROOT / "output" / "fern_documentary"
VIDEO = OUT_DIR / "fern_faceless_office_pickup_720p.mp4"
FPS, FRAMES = 24, 120

def log(message):
    print(f"[DOCUMENTARY_SCENE] {message}", flush=True)

def norm(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())

def glb_json(path):
    with path.open("rb") as stream:
        header = stream.read(20)
        if header[:4] != b"glTF":
            return {}
        length = int.from_bytes(header[12:16], "little")
        return json.loads(stream.read(length).decode("utf-8").rstrip(" \t\r\n\0"))

def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    return list(set(bpy.data.objects) - before)

def get_bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return (lo + hi) * 0.5, hi - lo

def choose_armature(objects):
    rigs = [obj for obj in objects if obj.type == "ARMATURE"]
    if not rigs:
        raise RuntimeError("Imported character asset does not contain a rigged armature.")
    rigs.sort(key=lambda rig: sum(child.type == "MESH" for child in rig.children), reverse=True)
    return rigs[0]

def import_character():
    glbs = sorted(ANIM_ROOT.rglob("*.glb"))
    if not glbs:
        raise RuntimeError("No GLB files were found in the KinemIQ archive.")

    mannequin = None
    pickup_file = None
    for path in glbs:
        meta = glb_json(path)
        has_mesh_skin = bool(meta.get("meshes")) and bool(meta.get("skins"))
        anim_names = [str(a.get("name", "")) for a in meta.get("animations", [])]
        if "mannequin" in norm(path.stem) and has_mesh_skin:
            mannequin = path
        if any("pick" in norm(name) for name in anim_names) or any(
            token in norm(path.stem) for token in ("pickup", "pick", "pickobject")
        ):
            pickup_file = path
    if mannequin is None:
        mannequin = next((p for p in glbs if bool(glb_json(p).get("meshes")) and bool(glb_json(p).get("skins"))), None)
    if mannequin is None:
        raise RuntimeError("No skinned mannequin model found. Archive files: " + ", ".join(p.name for p in glbs))

    character_objects = import_glb(mannequin)
    rig = choose_armature(character_objects)
    log(f"Imported mannequin model: {mannequin.name}")

    pickup_action = next((a for a in bpy.data.actions if "pick" in norm(a.name)), None)
    if pickup_file is not None and pickup_file != mannequin:
        before_actions = set(bpy.data.actions)
        extra_objects = import_glb(pickup_file)
        new_actions = list(set(bpy.data.actions) - before_actions)
        pickup_action = next((a for a in new_actions if "pick" in norm(a.name)), None)
        if pickup_action is None and new_actions:
            pickup_action = max(new_actions, key=lambda action: len(action.fcurves))
        log(f"Imported motion clip: {pickup_file.name}; actions={[a.name for a in new_actions]}")
        # Remove the clip's duplicate skeleton/mesh; retain its action and apply it to the mannequin.
        for obj in extra_objects:
            bpy.data.objects.remove(obj, do_unlink=True)
    if pickup_action is None:
        raise RuntimeError("Could not find a named pick-up action in the CC0 animation archive.")

    rig.animation_data_create()
    rig.animation_data.action = pickup_action
    animated_bones = set()
    for curve in pickup_action.fcurves:
        match = re.search(r'pose\.bones\["([^"]+)"\]', curve.data_path)
        if match:
            animated_bones.add(match.group(1))
    rig_bones = {bone.name for bone in rig.data.bones}
    overlap = len(animated_bones & rig_bones)
    if animated_bones and overlap / max(1, len(animated_bones)) < 0.65:
        raise RuntimeError(f"Pick-up rig mismatch: {overlap}/{len(animated_bones)} animated bones matched.")
    log(f"Assigned action {pickup_action.name}; matched bones {overlap}/{len(animated_bones)}")

    # Make the imported blank figure matte white, retaining its imported shape and topology.
    for obj in character_objects:
        if obj.type != "MESH":
            continue
        for material in obj.data.materials:
            if material is None:
                continue
            material.diffuse_color = (0.95, 0.96, 0.98, 1.0)
            if material.use_nodes:
                principled = next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if principled:
                    principled.inputs["Base Color"].default_value = (0.95, 0.96, 0.98, 1.0)
                    principled.inputs["Roughness"].default_value = 0.8
    return rig, character_objects, pickup_action

def find_pickup_prop(objects):
    # Prefer a separate cup/mug from the imported desk; never fabricate a substitute object.
    terms = ("mug", "cup", "teapot", "coffee", "book", "mouse")
    options = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        name = norm(obj.name)
        if any(term in name for term in terms):
            center, dims = get_bounds(obj)
            if max(dims) < 0.7 and dims.x * dims.y * dims.z < 0.08:
                rank = next((i for i, term in enumerate(terms) if term in name), 99)
                options.append((rank, obj, center, dims))
    if not options:
        mesh_names = [obj.name for obj in objects if obj.type == "MESH"]
        raise RuntimeError(
            "No separate imported hand-sized prop found. Need a distinct mug/cup/teapot/book/mouse mesh. "
            "Imported meshes: " + ", ".join(mesh_names[:100])
        )
    options.sort(key=lambda item: item[0])
    _, obj, center, dims = options[0]
    return obj, center, dims

def look_at(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()

def add_camera_lighting(focus):
    scene = bpy.context.scene
    camera_data = bpy.data.cameras.new("Documentary Camera")
    camera = bpy.data.objects.new("Documentary Camera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (focus.x + 4.1, focus.y - 6.2, focus.z + 3.0)
    camera_data.lens = 50
    look_at(camera, (focus.x, focus.y, focus.z + 0.55))
    scene.camera = camera

    lights = [
        ("Key Softbox", (focus.x + 1.0, focus.y - 3.0, focus.z + 4.8), 1050, 4.0),
        ("Fill Softbox", (focus.x - 4.0, focus.y - 0.5, focus.z + 2.8), 540, 3.0),
        ("Rim Softbox", (focus.x + 1.5, focus.y + 3.0, focus.z + 4.0), 820, 2.5),
    ]
    for name, location, energy, size in lights:
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        light = bpy.data.objects.new(name, data)
        scene.collection.objects.link(light)
        light.location = location
        look_at(light, focus)

def find_hand_bone(rig):
    candidates = [bone for bone in rig.pose.bones if "hand" in norm(bone.name) or "wrist" in norm(bone.name)]
    if not candidates:
        raise RuntimeError("The imported rig has no hand/wrist bone; refusing to render an incorrect pickup.")
    candidates.sort(key=lambda bone: (
        0 if any(side in norm(bone.name) for side in ("right", "r")) else 1,
        len(bone.name)
    ))
    return candidates[0]

def animate_pickup(rig, prop, prop_center, actor_location):
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, FRAMES
    rig.location = actor_location
    rig.keyframe_insert(data_path="location", frame=1)
    rig.location = (actor_location[0] + 0.12, actor_location[1] + 0.08, actor_location[2])
    rig.keyframe_insert(data_path="location", frame=32)

    hand = find_hand_bone(rig)
    prop.matrix_world.translation = prop_center
    prop.keyframe_insert(data_path="location", frame=1)
    prop.keyframe_insert(data_path="location", frame=43)

    # Key the externally imported prop to the animated palm after contact.
    for frame in (52, 64, 86, 120):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        hand_world = rig.matrix_world @ hand.matrix
        position = hand_world.translation.copy()
        position.z -= 0.04
        if frame == 52:
            position = prop_center.lerp(position, 0.35)
        prop.matrix_world.translation = position
        prop.keyframe_insert(data_path="location", frame=frame)
    scene.frame_set(1)
    log(f"Pickup prop={prop.name}; hand bone={hand.name}")

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    room_path = ASSET_ROOT / "grab3d_home_office_2k.glb"
    desk_path = ASSET_ROOT / "tevy_office_desk.glb"
    if not room_path.exists() or not desk_path.exists():
        raise RuntimeError("Room/desk imports missing; run download_assets.py first.")

    scene = bpy.context.scene
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.render.film_transparent = False

    room_objects = import_glb(room_path)
    log(f"Imported room set {room_path.name}; mesh_count={sum(o.type == 'MESH' for o in room_objects)}")
    for obj in room_objects:
        if obj.type == "MESH" and any(term in norm(obj.name) for term in ("plant", "monstera", "succulent")):
            obj.hide_render = True

    desk_objects = import_glb(desk_path)
    log(f"Imported desk furniture {desk_path.name}; mesh_count={sum(o.type == 'MESH' for o in desk_objects)}")
    prop, prop_center, prop_dims = find_pickup_prop(desk_objects + room_objects)
    log(f"Selected imported prop {prop.name}; size={tuple(round(v, 3) for v in prop_dims)}")

    rig, character_objects, action = import_character()
    mesh_objects = [obj for obj in character_objects if obj.type == "MESH"]
    points = [rig.matrix_world @ Vector(corner) for obj in mesh_objects for corner in obj.bound_box]
    if not points:
        raise RuntimeError("Imported mannequin contains no mesh geometry.")
    height = max(point.z for point in points) - min(point.z for point in points)
    if height <= 0.1:
        raise RuntimeError(f"Invalid imported mannequin height: {height}")
    scale = 1.78 / height
    rig.scale = (scale, scale, scale)
    bpy.context.view_layer.update()

    # Place the figure beside the imported desk and facing it; arms animate toward the object in front.
    actor_location = (prop_center.x - 0.88, prop_center.y - 0.10, 0.0)
    rig.location = actor_location
    direction = Vector((prop_center.x - actor_location[0], prop_center.y - actor_location[1], 0.0))
    rig.rotation_euler.z = math.atan2(direction.x, direction.y)  # KinemIQ mannequin faces +Y.
    bpy.context.view_layer.update()
    animate_pickup(rig, prop, prop_center, actor_location)

    focus = Vector((prop_center.x - 0.15, prop_center.y, max(0.8, prop_center.z)))
    add_camera_lighting(focus)
    scene.world.color = (0.12, 0.12, 0.12)

    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    for frame in (1, 43, 64, 120):
        scene.frame_set(frame)
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(OUT_DIR / f"qa_frame_{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.filepath = str(VIDEO)
    scene.frame_set(1)
    log(f"Rendering {FRAMES} frames at {FPS} fps: {VIDEO}")
    bpy.ops.render.render(animation=True)

    report = {
        "render": str(VIDEO.relative_to(ROOT)),
        "resolution": "1280x720", "fps": FPS, "duration_seconds": FRAMES / FPS,
        "frames": FRAMES, "audio": "none", "captions": "none",
        "room": {"name": room_path.name, "source": "https://grab3d.com/models/furniture/home-office/", "license": "CC0 1.0", "textures": "2K"},
        "desk": {"name": desk_path.name, "source": "https://tevy.dev/models/office-desk", "license": "CC0 1.0"},
        "character_source": "KinemIQ / Quaternius CC0 mannequin animation archive",
        "pickup_action": action.name, "pickup_prop": prop.name,
        "asset_policy": "External imported assets only; no generated mesh, room, furniture, prop, character or texture."
    }
    (OUT_DIR / "render_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    log("RENDER_COMPLETE " + json.dumps(report))

if __name__ == "__main__":
    main()
