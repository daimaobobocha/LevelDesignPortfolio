"""Rebuild the living room's white-light balance in both saved maps.

Run as a UE Python commandlet after saving and closing the editor.
Backups and reports are written outside the repository.
"""
import json
import shutil
import tempfile
from pathlib import Path

import unreal

root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out = Path(tempfile.mkdtemp(prefix='RE01_LivingWhiteLight_Save_'))
editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors_api = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
maps = ['LVL_LevelBuild', 'LVL_LevelBuild_Graybox']
report = {'maps': [], 'backup': str(out)}


def scene(actors):
    def path(obj):
        return obj.get_path_name() if obj else None
    return {
        a.get_name(): {
            'transform': [a.get_actor_location().to_tuple(), a.get_actor_rotation().to_tuple(), a.get_actor_scale3d().to_tuple()],
            'meshes': sorted((c.get_name(), path(c.static_mesh), [path(c.get_material(i)) for i in range(c.get_num_materials())])
                             for c in a.get_components_by_class(unreal.StaticMeshComponent)),
        } for a in actors
    }


def settings(c):
    color = c.get_editor_property('light_color')
    return {'intensity': c.intensity, 'radius': c.attenuation_radius,
            'inverse_squared': c.use_inverse_squared_falloff, 'falloff': c.light_falloff_exponent,
            'source': c.source_radius, 'soft_source': c.soft_source_radius,
            'specular': c.specular_scale, 'color': [color.r, color.g, color.b, color.a],
            'shadows': c.cast_shadows, 'visible': c.is_visible()}


for name in maps:
    shutil.copy2(root / 'Content' / (name + '.umap'), out / (name + '.umap'))
    assert editor.load_level('/Game/' + name)
    actors = actors_api.get_all_level_actors()
    before = scene(actors)
    assert sum(a.get_actor_label().startswith('Living Room Fill - ') for a in actors) == 4
    row = {'map': name, 'lights': []}
    untouched = {}
    for a in actors:
        group = a.get_components_by_class(unreal.PointLightComponent)
        for c in group:
            p = c.get_world_location()
            target = None
            if a.get_actor_label().startswith('Living Room Fill - '):
                target = (.5, 800)
            elif a.get_name() == 'BP_Light2_C_4':
                target = (2.5, 1700)
            elif a.get_class().get_name() == 'BP_Light1_C' and 800 < p.x < 1350 and 750 < p.y < 1300 and p.z < 490:
                target = (1.0 / len(group), 800)
            if target is None:
                untouched[(a.get_name(), c.get_name())] = settings(c)
                continue
            old = settings(c)
            a.modify()
            c.modify()
            # Flat distance response avoids intense pools on nearby soffits.
            # A quadratic range falloff still fades smoothly at the boundary.
            c.set_use_inverse_squared_falloff(False)
            c.set_light_falloff_exponent(2.0)
            c.set_intensity(target[0])
            c.set_attenuation_radius(target[1])
            c.set_light_color(unreal.LinearColor(1, 1, 1, 1))
            c.set_source_radius(35)
            c.set_soft_source_radius(55)
            c.set_specular_scale(0.0)
            row['lights'].append({'actor': a.get_name(), 'component': c.get_name(), 'before': old, 'after': settings(c)})
    current = scene(actors_api.get_all_level_actors())
    differences = {key: {'before': value, 'after': current.get(key)}
                   for key, value in before.items() if current.get(key) != value}
    if differences:
        (out / 'scene_differences.json').write_text(json.dumps(differences, indent=2))
        raise AssertionError('Scene changed: ' + str(out / 'scene_differences.json'))
    assert row['lights']
    assert editor.save_current_level()
    assert editor.load_level('/Game/' + name)
    actual = {(a.get_name(), c.get_name()): settings(c)
              for a in actors_api.get_all_level_actors()
              for c in a.get_components_by_class(unreal.PointLightComponent)}
    for light in row['lights']:
        assert actual[(light['actor'], light['component'])] == light['after']
    assert all(actual[key] == value for key, value in untouched.items())
    assert scene(actors_api.get_all_level_actors()) == before
    row['saved_and_verified'] = True
    report['maps'].append(row)

report['passed'] = True
(out / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
unreal.log('LIVING_WHITE_LIGHT_RESULT ' + str(out / 'report.json'))
