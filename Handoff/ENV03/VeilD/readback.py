"""UE 5.8.4 NullRHI. Verify the shipped bytes and material graph without resaving anything."""
from pathlib import Path
import hashlib
import json
import unreal as u

here = Path(__file__).resolve().parent
root = here.parents[2]
stage = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert stage == root/'Saved/ENV03/VeilDRelease'
manifest = (here/'Moonlit.sha256').read_text(encoding='utf8').splitlines()
assert len(manifest) == 36
assert manifest[:35] == (here.parent/'UE08/Moonlit.sha256').read_text(encoding='utf8').splitlines()
files = {}
for line in manifest:
    digest, path = line.split('  ')
    assert path.startswith('Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/')
    data = (stage/path).read_bytes()
    assert hashlib.sha256(data).hexdigest() == digest, path
    files[Path(path).stem] = (len(data), digest)
assert len(files) == 36
base = '/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/'
name = 'M_TrainingTarget_Veil'
size, sha = files[name]
assert size == 22727 and sha == 'c91c3ae45d3615a058f7c0463458d4ef4b66fac0f0da6ef5b6b2c8f4db8f9433'
registry = u.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous([base.rstrip('/')], True)
options = u.AssetRegistryDependencyOptions()
for key in ('include_hard_package_references', 'include_soft_package_references'):
    options.set_editor_property(key,True)
deps = sorted(str(n) for n in registry.get_dependencies(base+name,options))
assert [n for n in deps if n.startswith('/Game/')] == [base+'T_Cedar'], deps
def load(key):
    obj = u.EditorAssetLibrary.load_asset(base+key)
    assert obj and obj.get_name() == key, key
    return obj

m = load(name)
mesh = load('SM_TrainingTarget')
original = load('M_TrainingTarget')
assert mesh.get_material(0) == original
assert m.get_editor_property('blend_mode') == u.BlendMode.BLEND_TRANSLUCENT
assert m.get_editor_property('translucency_lighting_mode') == u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING
assert m.get_editor_property('translucency_pass') == u.MaterialTranslucencyPass.MTP_BEFORE_DOF
assert not m.get_editor_property('two_sided')
lib = u.MaterialEditingLibrary
def nodes(prop):
    todo = [lib.get_material_property_input_node(m,prop)]
    found = {}
    while todo:
        node = todo.pop()
        if node is None or node.get_path_name() in found:
            continue
        found[node.get_path_name()] = node
        todo.extend(lib.get_inputs_for_material_expression(m,node))
    assert found
    return list(found.values())

def controls(seq):
    return {str(n.get_editor_property('parameter_name')):n.get_editor_property('default_value')
            for n in seq if isinstance(n,u.MaterialExpressionScalarParameter)}

color = nodes(u.MaterialProperty.MP_BASE_COLOR)
tex = [n.get_editor_property('texture') for n in color if isinstance(n,u.MaterialExpressionTextureSample)]
assert tex == [load('T_Cedar')]
for prop,file in [(u.MaterialProperty.MP_OPACITY,'opacity.ush'),
                  (u.MaterialProperty.MP_EMISSIVE_COLOR,'fill.ush')]:
    network = nodes(prop)
    params = controls(network)
    assert params == {'OcclusionFade':1.0}, params
    src = network[0].get_editor_property('code').replace('\r\n','\n').strip()
    assert src == (here/file).read_text(encoding='utf8').strip(), file

report = dict(engine=u.SystemLibrary.get_engine_version(), packages=len(files),
              bytes_total=sum(row[0] for row in files.values()), asset=base+name, bytes=size, sha256=sha,
              hard_and_soft_package_dependencies=deps, base_color_texture=tex[0].get_path_name(),
              controls_in_opacity_and_emissive=params, matching_sources=['opacity.ush','fill.ush'],
              blend='BLEND_TRANSLUCENT',lighting='TLM_SURFACE_PER_PIXEL_LIGHTING',
              pass_name='MTP_BEFORE_DOF',two_sided=False,
              target=mesh.get_path_name(),slot0=mesh.get_material(0).get_path_name())
(stage/'readback.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
u.log('ENV03 VEILD RELEASE VERIFIED')
