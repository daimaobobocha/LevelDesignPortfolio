"""Bake the house interaction outline. Only stencil 237 belongs to the focus effect."""
import unreal as u

folder = '/Game/UI/Prompt'
name = 'M_FocusOutline'
assets = u.EditorAssetLibrary
lib = u.MaterialEditingLibrary
mat = assets.load_asset(folder+'/'+name) if assets.does_asset_exist(folder+'/'+name) else (
    u.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, u.Material, u.MaterialFactoryNew()))
mat.set_editor_property('material_domain', u.MaterialDomain.MD_POST_PROCESS)
mat.set_editor_property('blendable_location', u.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
# The game's subsystem references this material at startup. Update its existing
# expression in place so the editor never tries to destroy rooted nodes.
existing = next((n for n in u.ObjectIterator(u.MaterialExpressionCustom) if n.get_outer()==mat), None)
outline = existing or lib.create_material_expression(mat, u.MaterialExpressionCustom, -340, 0)
inputs = []
textures = [('SceneRGB', 'PPI_POST_PROCESS_INPUT0'), ('MaskValue', 'PPI_CUSTOM_STENCIL'),
            ('SurfaceZ', 'PPI_SCENE_DEPTH'), ('TargetZ', 'PPI_CUSTOM_DEPTH')]
for label, _ in textures:
    pin = u.CustomInput()
    pin.set_editor_property('input_name', label)
    inputs.append(pin)
if not existing:
    outline.set_editor_property('inputs', inputs)
outline.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3)
outline.set_editor_property('code', """
float3 base = SceneRGB.rgb;
if (MaskValue.r == 237) return base;
float2 uv = GetDefaultSceneTextureUV(Parameters, PPI_CustomStencil);
float2 stepUV = View.BufferSizeAndInvSize.zw;
float strength = 0;
[unroll] for (int i=0; i<8; ++i)
{
    float2 dir = float2(cos(i*0.78539816),sin(i*0.78539816));
    [unroll] for (int r=1; r<=2; ++r)
    {
        float2 q = ClampSceneTextureUV(uv + stepUV * dir * (r==1 ? 2.0 : 3.6), PPI_CustomStencil);
        if (SceneTextureLookup(q,PPI_CustomStencil,false).r != 237) continue;
        float z = SceneTextureLookup(q,PPI_CustomDepth,false).r;
        if (z <= min(SceneTextureLookup(q,PPI_SceneDepth,false).r, SurfaceZ.r)+1.0)
            strength = max(strength, r==1 ? 1.0 : 0.3);
    }
}
// Keep the rim distinct even against a whiteboard washed in flashlight light.
float3 gold = float3(1.0,0.91,0.61);
float light = dot(base,float3(0.21,0.72,0.07));
float3 halo = lerp(lerp(base,gold,0.24),base*0.36,smoothstep(0.28,0.74,light));
return strength==0 ? base : (strength<0.5 ? halo : gold);
""")
for i, (label, source) in enumerate([] if existing else textures):
    tex = lib.create_material_expression(mat, u.MaterialExpressionSceneTexture, -850, i*230)
    tex.set_editor_property('scene_texture_id', getattr(u.SceneTextureId, source))
    assert lib.connect_material_expressions(tex, 'Color', outline, label)
assert lib.connect_material_property(outline, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
lib.recompile_material(mat)
assert assets.save_loaded_asset(mat, False)
u.log('FOCUS material saved')
