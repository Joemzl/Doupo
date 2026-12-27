"""Five slots are diagnostic only. Keep all new imports under the isolated Trials root."""
import unreal as u
from pathlib import Path
from hashlib import sha256
import json,os

def setup(root,dst,cold):
    assert dst.endswith("/Trials/FitB_v03/")
    lib=u.EditorAssetLibrary
    tools=u.AssetToolsHelpers.get_asset_tools()
    edit=u.MaterialEditingLibrary
    new=os.getenv("TA10_ZONE03")=="1"
    inputs=root.parent.parent/("Bake03" if new else "Bake02")
    hashes=json.loads((inputs/"read.json").read_bytes())["sha"]
    result={}
    audit={}
    for label in ("Portrait","Arms"):
        maps={}
        for kind,mode,srgb,green in (("BaseColor","TC_DEFAULT",True,False),("Normal","TC_NORMALMAP",False,True),("ORM","TC_MASKS",False,False)):
            name=("T_QY_B03_" if new else "T_QY_")+label+"_"+kind
            file=inputs/(name+".png")
            assert sha256(file.read_bytes()).hexdigest()==hashes[label+"_"+kind+".png"]
            if not lib.does_asset_exist(dst+name):
                assert not cold
                task=u.AssetImportTask()
                task.automated=True
                task.save=False
                task.filename=str(file)
                task.destination_path=dst.rstrip("/")
                tools.import_asset_tasks([task])
                tex,=[o for o in task.get_objects() if isinstance(o,u.Texture2D)]
                assert tex.get_name()==name
            else:tex=lib.load_asset(dst+name)
            if not cold:
                tex.set_editor_property("compression_settings",getattr(u.TextureCompressionSettings,mode))
                if new:
                    group={"Normal":"TEXTUREGROUP_CHARACTER_NORMAL_MAP","BaseColor":"TEXTUREGROUP_CHARACTER","ORM":"TEXTUREGROUP_CHARACTER_SPECULAR"}[kind]
                    group=next(g for g in dir(u.TextureGroup) if g.replace("_","")==group.replace("_",""))
                    tex.set_editor_property("lod_group",getattr(u.TextureGroup,group))
                tex.set_editor_property("srgb",srgb)
                tex.set_editor_property("flip_green_channel",green)
                assert lib.save_loaded_asset(tex,only_if_is_dirty=False)
            assert tex.get_editor_property("srgb")==srgb
            assert tex.get_editor_property("flip_green_channel")==green
            assert tex.get_editor_property("compression_settings")==getattr(u.TextureCompressionSettings,mode)
            maps[kind]=tex
            audit[name]=[mode,srgb,green]
            if new:audit[name].append(str(tex.get_editor_property("lod_group")))
        name=("M_QY_Bake03_" if new else "M_QY_Bake02_")+label
        if lib.does_asset_exist(dst+name):
            mat=lib.load_asset(dst+name)
        else:
            assert not cold
            mat=tools.create_asset(name,dst.rstrip("/"),u.Material,u.MaterialFactoryNew())
            mat.set_editor_property("two_sided",True)
            for usage in ("MATUSAGE_SKELETAL_MESH","MATUSAGE_MORPH_TARGETS"):
                edit.set_material_usage(mat,getattr(u.MaterialUsage,usage))
            for i,(kind,sampler,outs) in enumerate((("BaseColor","COLOR",[("","BASE_COLOR")]),("Normal","NORMAL",[("","NORMAL")]),("ORM","MASKS",[("R","AMBIENT_OCCLUSION"),("G","ROUGHNESS"),("B","METALLIC")]))):
                node=edit.create_material_expression(mat,u.MaterialExpressionTextureSample,-400,340*i)
                node.set_editor_property("texture",maps[kind])
                node.set_editor_property("sampler_type",getattr(u.MaterialSamplerType,"SAMPLERTYPE_"+sampler))
                for channel,prop in outs:
                    assert edit.connect_material_property(node,channel,getattr(u.MaterialProperty,"MP_"+prop))
            edit.recompile_material(mat)
            assert lib.save_loaded_asset(mat,only_if_is_dirty=False)
        result[label]=mat
    return result,audit
