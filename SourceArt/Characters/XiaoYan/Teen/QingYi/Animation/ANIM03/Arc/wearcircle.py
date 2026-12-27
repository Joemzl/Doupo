import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from circlecheck import *
from hemcheck import *
from trialb import b
# Use only TA's in-memory geometry and drive functions. Skip their scene opening, export and file writes.
def pinned(k,h):
    f=folder/(k+'.py')
    assert sha(f)==h
    return f.read_text('utf8')
def block(k,h,start,end):
    text=pinned(k,h)
    return text[text.index(start):text.index(end,text.index(start))]
root=Path('../ART-29/SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29')
def rampx(x,a,b):return ease((x-a)/(b-a))
ns=dict(math=math,np=np,bpy=bpy,rig=rig,obj=obj,arr=arr,r=ramp,b=b,delta=delta,parts=base,matrix=matrix,
        fit=dict(ramp=rampx),pairs={},source=root,batch=dict(digest=sha),json=json)
exec(block('fit_surface','3267043120302058641a055057854d24728413c8bb1d7692aaa20c52e66daad0','def set_weights','def yoke'),ns)
b['surface']=dict(set_weights=ns['set_weights'])
exec(block('hem_preview_color','5e1b7b053581cb2edf94beab9acfd52b3251a965e2c656f95a8e523ff20442aa','def sync_materials','if __name__'),ns)
ns['sync_materials']()
surface=block('movie307','27eece1ae24699c7a13a0267e50bf27028b3e20ec87c2d8892d86749603ef482','    shirt = obj["QY_Tunic"]','def assess')
exec('def surface():\n'+surface,ns)
ns['surface']()
exec(block('fit_wear','2c652d033230d5992d0192d2d57f028aa88de75d35d795fc035be5057ef61268','def shape','if __name__'),ns)
ns.update(r=rampx,state=dict(pairs=ns['pairs']))
exec(block('wear_check','02dbbd5ccf8aa7cf87b2f525ac993be7a3e5ac626f8d3a29dc48d1c278365fd9','def drive','def crossing'),ns)
drive=ns['drive']
def dressed(p,grip=(.58,.58)):
    apply(p,grip)
    return drive()
def check():
    with (out/'circleWear.csv').open('w',newline='') as f:
        write=csv.writer(f,lineterminator='\n').writerow
        write(['run','r','sign','sample','L','R','Lcloth','Rcloth','drive','detail'])
        for radius,sign,N in [(66,1,60),(66,-1,60),(108,1,48),(108,-1,48),(82,1,54),(82,-1,54)]:
            cnt=[]
            for i in range(N+1):
                w=dressed(circle(sign,radius,i/N))
                hits=cross()
                dep=bpy.context.evaluated_depsgraph_get()
                cache={}
                def tr(n):
                    if n not in cache:cache[n]=BVHTree.FromObject(obs[n],dep)
                    return cache[n]
                parts=['FrontFlap','Facing_L','Lining_L','Tail_L','Tunic','Belt','Trouser_R','BackFlap','FacingRear_L','Head_H35']
                for key in ['Palm_R']+['Digit_'+k+'_R' for k in ('Index','Thumb','Middle','Ring','Pinky')]:
                    for target in parts:
                        count=len(tr(key).overlap(tr(target)))
                        if count:hits[target+'/'+key]=count
                hands=[sum(v for k,v in hits.items() if k.endswith(s)) for s in ('_L','_R')]
                cloth=[sum(len(tr(a).overlap(tr('Trouser_'+s))) for a in ['FrontFlap','Facing_L','Tail_L']) for s in 'LR']
                cnt.append(hands+cloth)
                write(['circle',radius,sign,i,*hands,*cloth,json.dumps(w),json.dumps(hits)])
            print(radius,sign,np.count_nonzero(cnt,axis=0),np.max(cnt,axis=0),flush=True)
    # Recreate the 157-point accepted arm comparison as a calibration control.
    for angle in (16,18):
        touched=[]
        for i in range(157):
            t=i/120
            p=read(t,True)
            k='upperarm_l'
            p[k]=(read(t,False)[k][0].slerp(p[k][0],angle/18),p[k][1])
            dressed(p,timeline('Run',t)[1])
            if cross():touched.append(i)
        print('control',angle,touched,flush=True)
if __name__=='__main__':check()
