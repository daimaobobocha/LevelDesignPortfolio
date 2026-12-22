"""Update existing room labels without rebuilding map textures or exploration.

Run through the UE Python commandlet. The shared widget is used by both maps.
"""
import json
import shutil
import tempfile
from pathlib import Path

import unreal

root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
names = json.loads((root / 'Tools/MapAuthoring/room_names.json').read_text(encoding='utf-8'))
layout_path = root / 'Tools/MapAuthoring/Generated/Exploration/exploration_layout.json'
layout = json.loads(layout_path.read_text(encoding='utf-8'))
rooms = {str(room['id']): room for room in layout['rooms']}
blueprint = unreal.load_asset('/Game/UI/Map/WBP_FullMap')
labels = {rid: unreal.find_object(blueprint, 'WidgetTree.RoomName_' + rid) for rid in rooms}
assert names and all(isinstance(label, unreal.TextBlock) for label in labels.values())
backup = Path(tempfile.mkdtemp(prefix='RE01_RoomNames_Backup_'))
shutil.copy2(root / 'Content/UI/Map/WBP_FullMap.uasset', backup / 'WBP_FullMap.uasset')
blueprint.modify()
for rid, label in labels.items():
    label.modify()
    label.set_text(unreal.Text(names.get(rid, rooms[rid]['name'])))
    room = rooms[rid]
    vertical = rid in ('104', '204', '211')
    width = 110 if vertical else min(110, room['size'][0] - 8)
    font_size = 13 if vertical or width >= 95 else 10
    center = [(2250 - room['anchor'][0]) * .24 - room['offset'][0],
              (1800 - room['anchor'][1]) * .24 - room['offset'][1]]
    room['label_offset'] = [center[0] - width / 2, center[1] - 12]
    room['label_size'] = [width, 24]
    room['label_font_size'] = font_size
    room['label_angle'] = 90 if vertical else 0
    slot = label.get_editor_property('slot')
    slot.modify()
    slot.set_position(unreal.Vector2D(*room['label_offset']))
    slot.set_size(unreal.Vector2D(*room['label_size']))
    label.set_render_transform_angle(room['label_angle'])
    font = label.get_editor_property('font')
    font.set_editor_property('size', font_size)
    outline = font.get_editor_property('outline_settings')
    outline.set_editor_property('outline_size', 1 if font_size < 12 else 2)
    font.set_editor_property('outline_settings', outline)
    label.set_editor_property('font', font)
unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
assert unreal.EditorAssetLibrary.save_loaded_asset(blueprint, False)

for room in layout['rooms']:
    room['name'] = names.get(str(room['id']), room['name'])
layout_path.write_text(json.dumps(layout, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
unreal.log('ROOM_NAMES_APPLIED ' + json.dumps(names, ensure_ascii=False))
unreal.log('ROOM_NAMES_BACKUP ' + str(backup))
