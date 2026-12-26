import unreal,json,tempfile
from pathlib import Path
data=json.loads(Path('C:/Users/Administrator/AppData/Local/Temp/RE01_EnemyAnimContacts_ht9g5wbi/contacts.json').read_text())
folder='/Game/Gameplay/EnemyFootsteps';lib=unreal.EditorAssetLibrary
notify=unreal.load_class(None,folder+'/BP_AN_EnemyFootstep.BP_AN_EnemyFootstep_C');assert notify
out=Path(tempfile.mkdtemp(prefix='RE01_EnemyFootstepInstall_'));report={'animations':[]};copies={}
for row in data['animations']:
    src=row['source'].split('.')[0];dest=folder+'/Animations/'+src.rsplit('/',1)[-1]+'_Enemy'
    a=lib.load_asset(dest) if lib.does_asset_exist(dest) else lib.duplicate_asset(src,dest);assert a
    track='Enemy Footsteps'
    if track not in [str(n) for n in unreal.AnimationLibrary.get_animation_notify_track_names(a)]:unreal.AnimationLibrary.add_animation_notify_track(a,track)
    unreal.AnimationLibrary.remove_animation_notify_events_by_track(a,track)
    kept=[]
    for c in row['contacts']:
        if any(c['bone']==k['bone'] and c['time']-k['time']<.25 for k in kept):continue
        kept.append(c)
    assert len(kept)>=2,src
    for c in kept:
        n=unreal.AnimationLibrary.add_animation_notify_event(a,track,c['time'],notify);assert n
        n.set_editor_property('FootBone',c['bone'])
    assert lib.save_loaded_asset(a,only_if_is_dirty=False)
    copies[row['source']]=a;report['animations'].append({'asset':dest,'contacts':kept})
src='/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run';dest=folder+'/BS_EnemyFootsteps'
bs=lib.load_asset(dest) if lib.does_asset_exist(dest) else lib.duplicate_asset(src,dest);assert bs
samples=bs.get_editor_property('sample_data')
for i,s in enumerate(samples):
    a=s.get_editor_property('animation')
    if a.get_path_name() in copies:
        s.set_editor_property('animation',copies[a.get_path_name()]);samples[i]=s
bs.set_editor_property('sample_data',samples)
bs.set_editor_property('notify_trigger_mode',unreal.NotifyTriggerMode.HIGHEST_WEIGHTED_ANIMATION)
assert lib.save_loaded_asset(bs,only_if_is_dirty=False)
assert all(s.get_editor_property('animation').get_path_name().startswith(folder) for s in bs.get_editor_property('sample_data') if s.get_editor_property('sample_value').y>0)
report['blendspace']=bs.get_path_name();report['passed']=True
(out/'report.json').write_text(json.dumps(report,indent=2))
unreal.log('ENEMY_FOOTSTEPS_INSTALL '+str(out/'report.json'))
