"""UE editor after bin_bags.py, pass -YardStage=<FBX directory>."""
from pathlib import Path
import sys
import unreal as u
base=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/'Tools'/'Yard'
sys.dont_write_bytecode=True
sys.path.insert(0,str(base))
from bag_layout import X,Y,Z,pressed
exec((base/'place_backyard.py').read_text(encoding='utf-8-sig').split('import shutil,tempfile')[0])
api=u.get_editor_subsystem(u.EditorActorSubsystem)
io=u.EditorLoadingAndSavingUtils

def plastic():
    name='M_BlackBinLiner'
    path=folder+'/'+name
    mat=assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    edit=u.MaterialEditingLibrary
    edit.delete_all_material_expressions(mat)
    mat.set_editor_property('two_sided',True)
    def node(kind,x,y,**props):
        n=edit.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)
        for key,value in props.items():n.set_editor_property(key,value)
        return n
    def link(a,b,pin):assert edit.connect_material_expressions(a,'',b,pin)
    def prop(a,pin):assert edit.connect_material_property(a,'',getattr(u.MaterialProperty,'MP_'+pin))
    color=node('VertexColor',-880,0)
    prop(color,'BASE_COLOR')
    prop(node('Constant',-260,-220,r=.32),'ROUGHNESS')
    prop(node('Constant',-260,-120,r=.58),'SPECULAR')
    # Faint sky reflection at grazing angles, including the unlit end of the porch.
    rim=node('Fresnel',-880,280,exponent=3.5)
    dim=node('Multiply',-730,280,const_b=.44)
    link(rim,dim,'A')
    lift=node('Add',-540,280,const_b=.10)
    link(dim,lift,'A')
    sheen=node('Multiply',-330,220)
    link(lift,sheen,'B')
    link(color,sheen,'A')
    prop(sheen,'EMISSIVE_COLOR')
    edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    return mat

film=plastic()
bags=import_part('SM_BlackBinBags',film)
location=u.Vector(X,Y,Z)
for save in (True,False):
    for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
        world=io.load_map('/Game/'+level)
        assert world
        actors=api.get_all_level_actors()
        lawn,=[a for a in actors if a.get_class().get_name()=='BP_SideLawn_C']
        existing=[a for a in actors if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh==bags]
        assert len(existing)<=1
        if save:
            pile=existing[0] if existing else api.spawn_actor_from_object(bags,location)
            pile.modify()
            pile.set_actor_label('Side lawn - Black bin bags')
            pile.set_folder_path('Exterior/Side lawn')
            pile.set_actor_location_and_rotation(location,u.Rotator(),False,True)
            # The grass blocker already encloses this corner. Keep the opening clear.
            pile.static_mesh_component.set_collision_profile_name('NoCollision')
            lawn.modify()
        else:
            pile,=existing
            assert (pile.get_actor_location()-location).length()<.1
            assert pile.static_mesh_component.get_material(0)==film
            assert str(pile.static_mesh_component.get_collision_profile_name())=='NoCollision'
        adjusted=0
        for c in lawn.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent):
            changes=[]
            for i in range(c.get_instance_count()):
                t=c.get_instance_transform(i,True)
                x,y=t.translation.x,t.translation.y
                if abs(x-X)>170 or abs(y-Y)>200:continue
                w,h=pressed(x,y,t.scale3d.x,t.scale3d.z)
                if abs(w-t.scale3d.x)+abs(h-t.scale3d.z)>.001:
                    t.scale3d=u.Vector(w,w,h)
                    changes.append((i,t))
            if changes:
                assert save
                c.modify()
                adjusted+=len(changes)
                for i,t in changes:assert c.update_instance_transform(i,t,True,True,True)
        if save:
            u.log('WIN pressed grass '+level+' '+str(adjusted))
            assert io.save_map(world,'/Game/'+level)
        else:u.log('WIN verified bags '+level)
