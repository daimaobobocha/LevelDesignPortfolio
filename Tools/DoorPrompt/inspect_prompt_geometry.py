import unreal
for name in ['BP_Door','BP_Door1','BP_Door2','BP_Door_OneSide','BP_Door_WithKey']:
    cls = unreal.load_class(None, '/Game/Actors/'+name+'.'+name+'_C')
    actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(cls, unreal.Vector())
    for c in actor.get_components_by_class(unreal.SceneComponent):
        unreal.log('PROMPT_GEOMETRY '+name+' '+c.get_name()+' '+str(c.get_world_transform()))
        if isinstance(c, unreal.StaticMeshComponent) and c.static_mesh:
            unreal.log('PROMPT_BOUNDS '+str(c.get_local_bounds()))
    unreal.get_editor_subsystem(unreal.EditorActorSubsystem).destroy_actor(actor)
