import unreal,json,tempfile
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_EnemyFootstepAudit_'));report={}
enemy=unreal.load_class(None,'/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2_C')
cdo=unreal.get_default_object(enemy);mesh=cdo.get_editor_property('mesh')
report['mesh']={'anim_class':str(mesh.get_editor_property('anim_class')),'mesh':str(mesh.get_editor_property('skeletal_mesh_asset'))}
report['sounds']=[]
for path in ('/Game/SFX/Enemy_walk','/Game/SFX/Character_walking'):
    a=unreal.load_asset(path);row={'path':path,'class':a.get_class().get_name()}
    for p in ('duration','looping','volume','pitch','sound_class_object','attenuation_settings','num_channels','sample_rate','import_data'):
        try:row[p]=str(a.get_editor_property(p))
        except Exception:pass
    task=unreal.AssetExportTask();task.object=a;task.filename=str(out/(a.get_name()+'.wav'));task.automated=True;task.prompt=False;task.replace_identical=True
    row['exported']=unreal.Exporter.run_asset_export_task(task)
    report['sounds'].append(row)
bs=unreal.load_asset('/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run')
report['blend_samples']=[]
for sample in bs.get_editor_property('sample_data'):
    a=sample.get_editor_property('animation')
    row={'sample_value':str(sample.get_editor_property('sample_value')),'animation':a.get_path_name() if a else None}
    if a:
        row['length']=a.get_editor_property('sequence_length')
        row['notifies']=[str(n) for n in unreal.AnimationLibrary.get_animation_notify_events(a)]
    report['blend_samples'].append(row)
(out/'report.json').write_text(json.dumps(report,indent=2))
unreal.log('ENEMY_FOOTSTEP_AUDIT '+str(out/'report.json'))
