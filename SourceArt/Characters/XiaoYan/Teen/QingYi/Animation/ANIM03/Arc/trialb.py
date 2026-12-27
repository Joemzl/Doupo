import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
import ast,csv
folder=Path('Saved/Anim03/TrialB').resolve()
script=folder/'fit_b_movie.py'
assert sha(script)=='d35e4f57765ab6ee2c57c861faf74506a753d883d137ce2826d8a49075c6f165'
source=folder/'QY_01_FitB_Study.blend'
assert sha(source)=='dc78973c67d5ada0c62b6cf5aec36d0f9d1029ed104d170d1486a42a0746b03e'
info=json.loads((folder/'poses.json').read_bytes())
assert sha(source)==info['source'] and sha(folder/'panels.npz')==info['panels']
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
obj=bpy.data.objects
fit.rig=rig=obj['Armature']
fit.s=s=bpy.context.scene
fit.P=P=bones=rig.pose.bones
import arc as api
api.P=P
fit.obs=obs={o.name.removeprefix('QY_'):o for o in s.objects if o.type=='MESH'}
with np.load(folder/'panels.npz') as z:b={'pieces':[name[2:] for name in z.files if name.startswith('4_')]}
assert len(P)==22 and len(b['pieces'])==8
def arr(v,k,n):
    data=np.empty((len(v),n),dtype=np.float32)
    v.foreach_get(k,data.ravel())
    return data
# Only the four pure panel helpers from the pinned local TA study copy; no movie I/O.
tree=ast.parse(script.read_bytes())
tree.body=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in ('matrix','init','ramp','update')]
assert len(tree.body)==4
exec(compile(tree,script.name,'exec'))
base=init()
for n in rig.keys():
    if n.startswith(('Look','Test_')):rig[n]=0
def at(t,k=''):
    if k:return get(k,t)
    return timeline('Run',t)[0]
def put(p,t):
    apply(p,timeline('Run',t)[1])
    return update(14)
def wrist():
    inv=Matrix(matrix('pelvis')).inverted()
    return [round(u*1000,2) for n in ('upperarm_l','lowerarm_l','hand_l') for u in inv@P[n].head]
def cross():
    dg=bpy.context.evaluated_depsgraph_get()
    def tree(n):return BVHTree.FromObject(obs[n],dg)
    hands={n:tree(n) for n in ['Palm_L']+['Digit_'+x+'_L' for x in ('Thumb','Index','Middle','Ring','Pinky')]}
    result={}
    for name in ['FrontFlap','Facing_L','Lining_L','Tail_L','Tunic','Belt','Trouser_L','BackFlap','FacingRear_L','Head_H35']:
        o=tree(name)
        for n,m in hands.items():
            count=len(o.overlap(m))
            if count:result['QY_'+name+'/'+obj[obs[n].name].name]=count
    return result
if __name__=='__main__':
    print('pieces',b)
    with np.load(folder/'panels.npz') as z:
        for fr,row in info['poses'].items():
            if int(fr)>31:continue
            t=row['sample']['t']
            hip=put(at(t),t)
            ref=row['sample']
            delta=max(np.abs(arr(key.data,'co',3)-z[fr+'_'+o.name]).max() for o,key,_,_ in base.values())
            hits=cross()
            print(fr,wrist(),hip,round(float(delta*1000),5),sum(hits.values()),flush=True)
