from pathlib import Path
import unreal as u
stage=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
root=Path(__file__).resolve().parents[3]
assert stage.parent==root/'Saved/ENV03' and stage.name in ('Pass8B','Pass8C','Pass8D')
src=root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE08'
dst='/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit'
editor=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
M=u.MaterialEditingLibrary
def load(key):
    obj=editor.load_asset(dst+'/'+key)
    assert obj,key
    return obj
def import_soil():
    task=u.AssetImportTask()
    task.filename=str(src/'T_Loam.png')
    task.destination_path=dst
    task.automated=True
    task.replace_existing=False
    tools.import_asset_tasks([task])
    assert task.imported_object_paths
    assert editor.save_loaded_asset(load('T_Loam'),False)
def shader(key,source,tex,energy):
    name='M_'+key
    assert not editor.does_asset_exist(dst+'/'+name)
    mat=tools.create_asset(name,dst,u.Material,u.MaterialFactoryNew())
    mat.set_editor_property('two_sided',True)
    def node(kind,x,y):
        return M.create_material_expression(mat,kind,x,y)
    def wire(a,b,slot,out=''):
        assert M.connect_material_expressions(a,out,b,slot),slot
    color=node(u.MaterialExpressionVertexColor,-1220,-10)
    if tex:
        sample=node(u.MaterialExpressionTextureSample,-1220,178)
        sample.set_editor_property('texture',load('T_'+tex))
        mult=node(u.MaterialExpressionMultiply,-893,80)
        wire(color,mult,'A')
        wire(sample,mult,'B','RGB')
        color=mult
    inputs={'Pigment':color}
    if key=='TrainingTarget':
        inputs.update(ST=node(u.MaterialExpressionTextureCoordinate,-875,261))
    else:
        inputs.update(WorldCm=node(u.MaterialExpressionWorldPosition,-875,272),N=node(u.MaterialExpressionPixelNormalWS,-875,480))
    calc=node(u.MaterialExpressionCustom,-625,45)
    names=[]
    for slot in inputs:
        item=u.CustomInput()
        item.set_editor_property('input_name',slot)
        names.append(item)
    calc.set_editor_property('inputs',names)
    calc.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    calc.set_editor_property('description','ENV03 '+key+' foreground')
    code=(src/(source+'.ush')).read_text(encoding='utf8')
    calc.set_editor_property('code',code.replace('MOON_GAIN','0.60' if key=='Verge' else '1.0'))
    for slot,expr in inputs.items():wire(expr,calc,slot)
    assert M.connect_material_property(calc,'',u.MaterialProperty.MP_BASE_COLOR)
    rough=node(u.MaterialExpressionConstant,-250,170)
    rough.set_editor_property('r',.83)
    assert M.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    ambient=node(u.MaterialExpressionMultiply,-250,330)
    ambient.set_editor_property('const_b',energy)
    wire(calc,ambient,'A')
    assert M.connect_material_property(ambient,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    M.recompile_material(mat)
    assert editor.save_loaded_asset(mat,False)
    u.log('ENV03 built '+key)
import_soil()
shader('TrainingTarget','hemp','Cedar',.37)
shader('Ancient','bark','Bark',.265)
shader('Crown','leaf','Stone',.28)
shader('Verge','leaf',None,.23)
u.log('ENV03 MATERIALS FINISHED')
