"""Prepare enemy-only locomotion copies with measured foot-contact notifies."""
import unreal,json,tempfile,math
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_EnemyAnimContacts_'));report={'animations':[]}
root='/Game/Gameplay/EnemyFootsteps'
registry=unreal.AssetRegistryHelpers.get_asset_registry()
report['abp_dependencies']=[str(p) for p in registry.get_dependencies('/Game/Characters/Mannequins/Anims/Unarmed/ABP_Enemy',unreal.AssetRegistryDependencyOptions())]
source=unreal.load_asset('/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run')
animations={s.get_editor_property('animation').get_path_name():s.get_editor_property('animation') for s in source.get_editor_property('sample_data') if s.get_editor_property('sample_value').y>0}
for path,a in animations.items():
    length=a.get_editor_property('sequence_length');n=round(length*60);curves={b:[] for b in ('foot_l','foot_r')}
    options=unreal.AnimPoseEvaluationOptions()
    for i in range(n):
        pose=unreal.AnimPoseExtensions.get_anim_pose_at_time(a,i*length/n,options)
        for b in curves:
            trans=unreal.AnimPoseExtensions.get_bone_pose(pose,b,unreal.AnimPoseSpaces.WORLD)
            curves[b].append(trans.translation.z)
    contacts=[]
    for bone,values in curves.items():
        low=min(values);high=max(values);threshold=low+max(2.,(high-low)*.12)
        for i,v in enumerate(values):
            if v<=threshold and values[i-1]>threshold:
                contacts.append({'bone':bone,'time':i*length/n,'z':v,'low':low,'high':high})
    report['animations'].append({'source':path,'length':length,'contacts':sorted(contacts,key=lambda c:c['time'])})
(out/'contacts.json').write_text(json.dumps(report,indent=2))
unreal.log('ENEMY_ANIM_CONTACTS '+str(out/'contacts.json'))
