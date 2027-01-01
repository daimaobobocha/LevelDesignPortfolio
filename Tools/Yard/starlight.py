"""Apply outdoor-only, diffuse night lighting in the two house levels."""
import unreal as u

LEVELS=('LVL_LevelBuild','LVL_LevelBuild_Graybox')
# Opposing azimuths keep the vertical faces of both fences readable.
STARS={'Starlight - Key':(-37,34,0.16), 'Starlight - Rim':(-30,-146,0.105)}
YARD_FILL={'Frontyard Light - Drive','Frontyard Light - Steps','Frontyard Light - Lawn',
           'Yard Light - Lawn South','Yard Light - Lawn Middle','Yard Light - Lawn North'}
# These short beams point away from the building onto the path and BSP stairs.
PATH_BEAMS={'Yard beam - Garden path','Yard beam - Rear steps'}
api=u.get_editor_subsystem(u.EditorActorSubsystem)
io=u.EditorLoadingAndSavingUtils

def exterior(a):
    folder=str(a.get_folder_path())
    return folder.startswith('Exterior/') and not folder.startswith('Exterior/Front Windows')

def channels(c,both):
    c.modify()
    c.set_lighting_channels(both,True,False)

def apply():
    actors={a.get_actor_label():a for a in api.get_all_level_actors()}
    for label,a in actors.items():
        if exterior(a):
            for m in a.get_components_by_class(u.StaticMeshComponent):
                if m.static_mesh:
                    a.modify()
                    channels(m,True)
        if label in PATH_BEAMS:
            a.modify()
            c=a.get_component_by_class(u.SpotLightComponent)
            c.modify()
            c.set_lighting_channels(True,False,False)
        if label in YARD_FILL:
            a.modify()
            channels(a.get_component_by_class(u.LocalLightComponent),False)
    for i,(label,(pitch,yaw,power)) in enumerate(STARS.items()):
        pos=u.Vector(3450,1350+i*150,930)
        rot=u.Rotator(pitch=pitch,yaw=yaw)
        a=actors.get(label) or api.spawn_actor_from_class(u.DirectionalLight,pos,rot)
        assert isinstance(a,u.DirectionalLight)
        a.modify()
        a.set_actor_label(label)
        a.set_folder_path('Exterior/Starlight')
        a.set_actor_location_and_rotation(pos,rot,False,True)
        c=a.get_component_by_class(u.DirectionalLightComponent)
        channels(c,False)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_editor_property('atmosphere_sun_light',False)
        c.set_editor_property('volumetric_scattering_intensity',0.)
        c.set_editor_property('indirect_lighting_intensity',0.)
        c.set_editor_property('affect_translucent_lighting',False)
        c.set_cast_shadows(False)
        c.set_specular_scale(0.)
        c.set_light_color(u.LinearColor(.52,.69,1.,1.))
        c.set_intensity(power)

def verify(actors):
    found=set()
    count=0
    for a in actors:
        label=a.get_actor_label()
        if label in PATH_BEAMS:
            c=a.get_component_by_class(u.SpotLightComponent)
            assert c.get_editor_property('lighting_channels').to_tuple()==(True,False,False)
            found.add(label)
        if label in STARS or label in YARD_FILL:
            c=a.get_component_by_class(u.LightComponent)
            assert c.get_editor_property('lighting_channels').to_tuple()==(False,True,False),label
            assert not c.cast_shadows
            if label in STARS:
                pitch,yaw,power=STARS[label]
                assert abs(c.intensity-power)<.001 and c.is_visible()
                assert not c.get_editor_property('atmosphere_sun_light')
                assert abs(c.get_world_rotation().pitch-pitch)<.1 and abs(c.get_world_rotation().yaw-yaw)<.1
            found.add(label)
        for m in a.get_components_by_class(u.StaticMeshComponent):
            if not m.static_mesh:continue
            ch=m.get_editor_property('lighting_channels').to_tuple()
            assert ch[1]==exterior(a),(label,m.get_name(),ch)
            if ch[1]:count+=1
    assert found==set(STARS)|YARD_FILL|PATH_BEAMS,found
    assert count>75,count
    u.log('CHECK exterior receivers '+str(count))

# Only passive props. Keep the beam, lens, screens, lights and interaction feedback emissive.
PASSIVE_PROPS = (
    '/Game/Gameplay/Flashlight/M_FlashlightGrip',
    '/Game/Gameplay/Flashlight/M_FlashlightMetal',
    '/Game/Gameplay/Keys/M_KeyBrass',
    '/Game/Gameplay/CodeSafe/M_SafeMetal',
    '/Game/Gameplay/CodeSafe/M_SafeTrim',
    '/Game/Gameplay/CodeSafe/M_SafeInset',
    '/Game/Gameplay/CodeSafe/M_BirthdayNote',
    '/Game/Gameplay/StudyWhiteboard/M_WhiteboardFrame',
    '/Game/Gameplay/StudyWhiteboard/M_WhiteboardSurface',
    '/Game/Gameplay/StudyWhiteboard/M_CasterRubber',
    '/Game/Gameplay/StudyWhiteboard/M_NotesPaper',
    '/Game/Gameplay/StudyWhiteboard/M_NotesAgedPaper',
    '/Game/Gameplay/StudyWhiteboard/M_NotesTape',
    '/Game/Gameplay/StudyWhiteboard/M_NotesSticky',
    '/Game/Gameplay/StudyWhiteboard/M_NotesPrint',
    '/Game/Gameplay/StudyWhiteboard/M_EvidenceBlackString',
    '/Game/Gameplay/StudyWhiteboard/M_ChessClue',
    '/Game/Gameplay/StudyWhiteboard/M_EvidencePhotos',
    '/Game/Gameplay/StudyWhiteboard/M_EvidenceFiles',
    '/Game/Gameplay/StudyWhiteboard/M_MarkerInk',
    '/Game/Props/StudyPC/M_LaundryNote',
    '/Game/Props/EndgameMagazine/M_EndgameCover',
    '/Game/Props/Garage/M_GarageHatch',
)

def remove_fake_glow():
    edit=u.MaterialEditingLibrary
    p=u.MaterialProperty
    changed=[]
    for path in PASSIVE_PROPS:
        m=u.load_asset(path)
        assert isinstance(m,u.Material),path
        node=edit.get_material_property_input_node(m,p.MP_EMISSIVE_COLOR)
        if not node:continue
        base=edit.get_material_property_input_node(m,p.MP_BASE_COLOR)
        assert base and node!=base and m.get_editor_property('shading_model')!=u.MaterialShadingModel.MSM_UNLIT,path
        assert isinstance(node,(u.MaterialExpressionConstant3Vector,u.MaterialExpressionMultiply)),path
        m.modify()
        edit.delete_material_expression(m,node)
        assert not edit.get_material_property_input_node(m,p.MP_EMISSIVE_COLOR),path
        assert edit.get_material_property_input_node(m,p.MP_BASE_COLOR)==base
        edit.recompile_material(m)
        changed.append(m)
    for m in changed:
        assert u.EditorAssetLibrary.save_loaded_asset(m,False)
    u.log('CHECK passive material updates '+str(len(changed)))

if __name__=='__main__':
    remove_fake_glow()
    for lvl in LEVELS:
        w=io.load_map('/Game/'+lvl)
        assert w
        apply()
        verify(api.get_all_level_actors())
        assert io.save_map(w,'/Game/'+lvl)
    for lvl in LEVELS:
        assert io.load_map('/Game/'+lvl)
        verify(api.get_all_level_actors())
        u.log('CHECK reload '+lvl)
