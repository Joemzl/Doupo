import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from wearcircle import *
# Use geometry-only helpers from the exact copied TA and ART inputs in a fresh 307af89 scene.
def hem(label):
    if label=='sent':return
    seam=block('wear_seam','e9d9fbf9c837914671f8d2bfdd180beb6001b6a7b9db87a03b172b41c8e261ed','def patch','def sample')
    origin=base['Tail_L'][2]
    fade=np.ones((len(origin),1))
    source=folder/'falloff.csv'
    assert sha(source)=='f632df3511b7fa355c2a3ee4189d5a4d876c21e48bdb8b9d700fe261dcd743af'
    for row in csv.DictReader(source.read_text().splitlines()):fade[int(row['id'])]=float(row['w24'])
    scope=dict(state=dict(arr=arr,r=ramp),orig=origin,fade=fade,tail=obj['QY_Tail_L'],np=np,obj=obj,arr=arr,r=ramp)
    exec(seam,scope)
    if label=='p1':
        exec(block('wear_p1','f49451a74f75a1669ffff7635db2ad71d2c5c587233158779c8dc32d8369b75e','def change','def angles'),scope)
        scope['adjust']()
    else:
        assert label=='Hem04'
        scope['patch']('soft')
        scope['patch']('relief')
        assert sha(folder/'Front.npz')=='79d406875a452ee6d29691a57e65666f66b8f1d8ee8c981dc6f487b460513259'
        assert sha(folder/'hem_right.py')=='342293d56a66e534f6505c778274d91317ba9ec366c8d69c4ecf53323f900189'
        runpy.run_path(str(folder/'hem_right.py'))['replace_trial'](obj['QY_FrontFlap'],folder/'Front.npz')
    bpy.context.view_layer.update()
def right(p,angle):
    if angle<=0:return p
    p=p.copy()
    axis=worldq('pelvis',p)@Vec((0,-1,0))
    setworld('upperarm_r',p,Quaternion(axis,math.radians(-angle))@worldq('upperarm_r',p))
    return p
def crossing():
    dep=bpy.context.evaluated_depsgraph_get()
    trees={}
    def tree(k):
        if k not in trees:trees[k]=BVHTree.FromObject(obs[k],dep)
        return trees[k]
    items='FrontFlap BackFlap Facing_L FacingRear_L Tail_L Lining_L Belt Tunic Trouser_L Trouser_R Head_H35'.split()
    results={}
    for side in 'LR':
        for k in ['Palm','Cuff','Forearm']+['Digit_'+n for n in ['Thumb','Index','Middle','Ring','Pinky']]:
            hand=k+'_'+side
            for name in items:
                pairs=tree(hand).overlap(tree(name))
                if pairs:results[hand+'/'+name]=len(pairs)
    return results
def values(p,t):
    driveData=dressed(p,timeline('Run',t)[1])
    hits=crossing()
    counts=[sum(v for k,v in hits.items() if k.split('/')[0].endswith(side) and k.startswith(n)) for side in 'LR' for n in [('Palm','Digit'),('Cuff','Forearm')]]
    return [*counts,*[round(v*1000,2) for side in 'lr' for v in P['hand_'+side].head],driveData.get('maxGap_mm',0),json.dumps(hits)]
def gain(t):
    u=(min(t,1.1)-.2)%.6
    return ease(u/.077)*ease((.404-u)/.187)*ease((1.18-t)/.08)
if __name__=='__main__':
    hem('Hem04')
    f=out/'hem04scan.csv'
    with f.open('w',newline='') as file:
        w=csv.writer(file,lineterminator='\n').writerow
        w(['angle','i','L','armL','R','armR','lx','ly','lz','rx','ry','rz','gap','details'])
        for angle in [0,12,14,16]:
            hit=[]
            for i in range(157):
                t=i/120
                result=values(right(read(t,True),angle*gain(t)),t)
                if any(result[:4]):hit.append(i)
                w([angle,i,*result])
            print(angle,hit,flush=True)
