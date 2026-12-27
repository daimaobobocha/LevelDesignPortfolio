"""Import two 3x3 evidence sheets or use -BlurEvidenceOnly on the existing textures."""
from pathlib import Path
import unreal as u

folder = '/Game/Gameplay/StudyWhiteboard'
asset = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
lib = u.MaterialEditingLibrary
p = u.MaterialProperty


def import_sheet(name, flag):
    src = Path(u.SystemLibrary.get_command_line().split(flag + '=')[1].split()[0])
    assert src.is_file()
    task = u.AssetImportTask()
    for k, v in dict(filename=str(src), destination_path=folder, destination_name=name,
                     automated=True, save=False, replace_existing=True, factory=u.TextureFactory()).items():
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    tex = asset.load_asset(folder + '/' + name)
    assert tex and tex.blueprint_get_size_x() == tex.blueprint_get_size_y()
    tex.set_editor_property('srgb', True)
    tex.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_BC7)
    tex.set_editor_property('address_x', u.TextureAddress.TA_CLAMP)
    tex.set_editor_property('address_y', u.TextureAddress.TA_CLAMP)
    tex.set_editor_property('mip_gen_settings', u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    assert asset.save_loaded_asset(tex, False)
    return tex


def surface(name, tex=None):
    path = folder + '/' + name
    mat = asset.load_asset(path) if asset.does_asset_exist(path) else tools.create_asset(
        name, folder, u.Material, u.MaterialFactoryNew())
    lib.delete_all_material_expressions(mat)
    mat.set_editor_property('two_sided', True)

    def node(cls, x, y):
        return lib.create_material_expression(mat, cls, x, y)

    if tex:
        img = node(u.MaterialExpressionTextureSample, -740, 0)
        img.set_editor_property('texture', tex)
        # Inset each of the 3x3 atlas cells to avoid filtering across paper edges.
        uv = node(u.MaterialExpressionTextureCoordinate, -1610, 0)
        inset = node(u.MaterialExpressionCustom, -1190, 0)
        pin = u.CustomInput()
        pin.set_editor_property('input_name', 'SheetUV')
        inset.set_editor_property('inputs', [pin])
        inset.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT2)
        inset.set_editor_property('code', 'float2 cell = SheetUV * 3.0; return (floor(cell) + clamp(frac(cell), 0.042, 0.958)) / 3.0;')
        assert lib.connect_material_expressions(uv, '', inset, 'SheetUV')
        assert lib.connect_material_expressions(inset, '', img, 'UVs')
    for i, prop in enumerate([p.MP_BASE_COLOR, p.MP_EMISSIVE_COLOR]):
        if tex:
            value = node(u.MaterialExpressionMultiply, -320, -100 + 200*i)
            value.set_editor_property('const_b', [.42, .095][i])
            assert lib.connect_material_expressions(img, 'RGB', value, 'A')
        else:
            value = node(u.MaterialExpressionConstant3Vector, -320, -130 + 210*i)
            value.set_editor_property('constant', u.LinearColor([.49, .21][i], .003, .007, 1))
        assert lib.connect_material_property(value, '', prop)
    for i, (prop, v) in enumerate([(p.MP_ROUGHNESS, .86), (p.MP_SPECULAR, .04)]):
        c = node(u.MaterialExpressionConstant, -300, 310 + 140*i)
        c.set_editor_property('r', v)
        assert lib.connect_material_property(c, '', prop)
    lib.recompile_material(mat)
    assert asset.save_loaded_asset(mat, False)
    u.log('CHESS saved ' + name)


existing = '-BlurEvidenceOnly' in u.SystemLibrary.get_command_line()
for kind, flag in [('Photos', '-MapsPNG'), ('Files', '-DocsPNG')]:
    name = 'T_Evidence' + kind
    texture = asset.load_asset(folder + '/' + name) if existing else import_sheet(name, flag)
    assert texture, name
    # Downsample only the built texture, preserving the full-resolution source.
    # Each photo or document gets 12x12 filtered texels. Chess is a separate asset.
    texture.set_editor_property('power_of_two_mode', u.TexturePowerOfTwoSetting.RESIZE_TO_SPECIFIC_RESOLUTION)
    texture.set_editor_property('resize_during_build_x', 36)
    texture.set_editor_property('resize_during_build_y', 36)
    texture.set_editor_property('filter', u.TextureFilter.TF_BILINEAR)
    assert asset.save_loaded_asset(texture, False)
    surface('M_Evidence' + kind, texture)
if not existing:
    surface('M_EvidenceThread')
