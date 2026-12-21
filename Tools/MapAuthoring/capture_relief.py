"""Run in UE with LVL_LevelBuild open and -ExecutePythonScript. No level is saved."""
import tempfile
import time

import unreal as u

directory = tempfile.mkdtemp(prefix='RE01_Relief_').replace('\\', '/') + '/'
u.log('Floor capture directory: ' + directory)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
with open(directory + 'boxes.txt', 'w') as stream:
    for actor in actors.get_all_level_actors():
        if actor.get_class().get_name() == 'Brush':
            p, b = actor.get_actor_bounds(False)
            kind = int(actor.get_editor_property('brush_type').value)
            bounds = (p.x, p.y, p.z, b.x, b.y, b.z)
            print(actor.get_actor_label().replace(' ', '_'), kind,
                  *map(round, bounds), file=stream)


def shoot(floor, height):
    camera = actors.spawn_actor_from_class(
        u.SceneCapture2D, u.Vector(1030, 200, height),
        u.Rotator(roll=0, pitch=-90, yaw=0), transient=True)
    component = camera.capture_component2d
    component.set_editor_property('projection_type', u.CameraProjectionMode.ORTHOGRAPHIC)
    component.set_editor_property('ortho_width', 3600)
    component.set_editor_property('auto_calculate_ortho_planes', False)
    component.set_editor_property('capture_every_frame', False)
    captures = [
        (u.SceneCaptureSource.SCS_BASE_COLOR, u.TextureRenderTargetFormat.RTF_RGBA8, f'color{floor}.png'),
        (u.SceneCaptureSource.SCS_SCENE_DEPTH, u.TextureRenderTargetFormat.RTF_RGBA16F, f'depth{floor}.hdr'),
    ]
    for mode, fmt, name in captures:
        target = u.RenderingLibrary.create_render_target2d(world, 2160, 1800, fmt)
        component.set_editor_property('texture_target', target)
        component.set_editor_property('capture_source', mode)
        component.capture_scene()
        u.RenderingLibrary.export_render_target(world, target, directory, name)


def tick(dt):
    if time.monotonic() - start < 12:
        return
    u.unregister_slate_post_tick_callback(handle)
    try:
        shoot(1, 395)
        shoot(2, 695)
    finally:
        u.EditorPythonScripting.set_keep_python_script_alive(False)


start = time.monotonic()
u.EditorPythonScripting.set_keep_python_script_alive(True)
handle = u.register_slate_post_tick_callback(tick)
