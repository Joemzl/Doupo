"""Temporary head transfer only. Called by ue_read.py in the isolated project."""


def inspect_head():
    sk,clip = "SK_TA10_Head","A_TA10_Head"
    folder = ROOT/"Content/TA10"
    hashes = lambda:{p.stem:file_hash(p) for p in folder.glob("*.uasset")}
    before = hashes()
    reload = bool(before)
    if reload:
        assert json.loads((ROOT/"import.json").read_text())["packages"]==before
    mesh = lib.load_asset(DEST+sk) if reload else load_fbx(sk)
    skel = mesh.get_editor_property("skeleton")
    comp = u.SkeletalMeshComponent()
    comp.set_skeletal_mesh_asset(mesh)
    bones = [str(comp.get_bone_name(i)) for i in range(comp.get_num_bones())]
    assert len(bones)==22 and set(bones)==set(ref["parents"]) and bones[0]=="root",bones
    assert all(str(comp.get_parent_bone(k))==ref["parents"][k] for k in bones[1:])
    morphs = sorted(str(n) for n in mesh.get_all_morph_target_names())
    assert morphs==sorted(ref["rows"][0]),morphs
    seq = lib.load_asset(DEST+clip) if reload else load_fbx(clip,skel)
    assert seq.get_editor_property("skeleton")==skel
    peak = 0
    for row in ref["rows"]:
        for k,w in row.items():
            comp.set_morph_target(k,w)
            peak = max(peak,abs(comp.get_morph_target(k)-w))
    assert peak<1.e-4,peak
    u.log("TA10 HEAD CONTROLS "+str(morphs))
    anim = u.AnimationLibrary
    if not reload:
        for k in morphs:
            anim.add_curve(seq,k,u.RawCurveTrackTypes.RCT_FLOAT,False)
            anim.add_float_curve_keys(seq,k,[i/60 for i in range(len(ref["rows"]))],[r[k] for r in ref["rows"]])
        for asset in (skel,mesh,seq):
            assert lib.save_loaded_asset(asset,only_if_is_dirty=False)
    opt = u.AnimPoseEvaluationOptions()
    pose = ext.get_anim_pose_at_time(seq,0.,opt)
    rest = {k:transform(ext.get_ref_bone_pose(pose,k,world))[0] for k in bones}
    err = max(math.dist(rest[k][:3],ref["rest"][k]) for k in bones)
    assert err<.05 and rest["hand_l"][1]<0<rest["hand_r"][1]
    box = mesh.get_imported_bounds()
    crown = box.origin.z+box.box_extent.z
    assert abs(crown-174)<.05,crown
    result = dict(engine=u.SystemLibrary.get_engine_version(),bones=bones,morphs=morphs,
                  crown=crown,materials=len(mesh.materials),rest_cm=err,max_weight_error=peak)
    raw_q = []
    for label,mode in (("raw",u.AnimDataEvalType.RAW),("compressed",u.AnimDataEvalType.COMPRESSED)):
        if not reload and label=="compressed":
            continue
        opt.set_editor_property("evaluation_type",mode)
        stats = sample(seq,ref["clip"],bones,mode,None)
        curve_err = 0
        angles = {}
        closed = {}
        angular = 0
        for i,row in enumerate(ref["rows"]):
            pose = ext.get_anim_pose_at_time(seq,min(i/60,seq.get_play_length()),opt)
            for k,v in row.items():
                actual = ext.get_curve_weight(pose,k)
                if label=="compressed" and i in (26,120,168,286,340):
                    closed.setdefault(i,{})[k] = actual
                curve_err = max(curve_err,abs(actual-v))
            q = transform(ext.get_bone_pose(pose,"head",world))[0][3:]
            if label=="raw":
                raw_q.append(q)
            dot = abs(sum(a*b for a,b in zip(q,raw_q[i])))/(math.hypot(*q)*math.hypot(*raw_q[i]))
            angular = max(angular,2*math.degrees(math.acos(min(1.,dot))))
            if i in (0,20,26,40,52,76,108,120,162,168,202,228,252,284,340,376):
                angles[i] = 2*math.degrees(math.acos(min(1.,abs(sum(a*b for a,b in zip(q,rest["head"][3:]))))))
        result[label] = dict(stats,compression_peak_deg=angular,curve_max_error=curve_err,head_angle_deg=angles)
        if closed:
            result[label]["closed"] = closed
    result["packages"] = hashes()
    assert set(result["packages"])=={sk,sk+"_Skeleton",clip} and (not reload or before==result["packages"])
    phase = "reload" if reload else "import"
    (ROOT/(phase+".json")).write_text(json.dumps(result,indent=2,allow_nan=False))
    u.log("TA10 "+phase.upper()+" PASS")


inspect_head()
