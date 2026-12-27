"""ART-29 FaceP1 follow-up on the 7b34449 private study. No upstream writes."""
from pathlib import Path
import bpy,sys,runpy,json,hashlib
import numpy as np
root=Path(__file__).resolve().parent
base=runpy.run_path(str(root/'face_wear.py'))
coords,move,ramp,norm,loops,unit=[base[n] for n in ('coords','move','ramp','norm','loops','unit')]

def anchor():
    # Same offsets at coincident boundaries across all three parts.
    by_pos={}
    names=('QY_Neck','QY_Tunic','QY_Collar')
    for n in names:
        m=bpy.data.objects[n].data
        v=coords(m.vertices)
        f=np.array([p.vertices[:] for p in m.polygons])
        t=v[f]
        ny=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,1]
        sums=np.bincount(f.ravel(),weights=np.repeat(ny,3),minlength=len(v))
        for i,s in enumerate(sums):
            x,y,z=v[i]
            if 1375<z<1411 and abs(x)<39 and -60<y<-20:
                k=tuple(v[i].round(3))
                by_pos[k]=by_pos.get(k,0)+s
    return by_pos
def touch(o,shifts):
    if o.name not in ('QY_Head_H35','QY_Cord_L','QY_Cord_R','QY_Neck','QY_Tunic','QY_Collar'):return
    m=o.data
    v=coords(m.vertices)
    x,y,z=v.T
    if o.name.startswith('QY_Cord'):
        sign=1 if o.name=='QY_Cord_L' else -1
        d=np.zeros_like(v).reshape(14,12,3)
        d[:5,:,:]=np.array([[10*sign,32,9],[2*sign,17,11],[-8*sign,5,7],[-5*sign,-1,3],[0,-1,.6]])[:,None,:]
        change=d.reshape(-1,3)
    elif o.name!='QY_Head_H35':
        change=np.zeros_like(v)
        ids=np.where((z>1375)&(z<1411)&(abs(x)<39)&(y<-20)&(y>-60))[0]
        sign=np.array([shifts.get(tuple(p.round(3)),0) for p in v[ids]])
        u=(ramp(1375,1388,z)*ramp(1411,1397,z)*ramp(38,30,abs(x))*ramp(-59,-42,y)*ramp(-20,-32,y))
        change[ids,1]=u[ids]*np.where(sign>0,2.9,-1.5)
    else:
        change=np.zeros_like(v)
        # Round the shallow submental hollow in the sagittal plane.
        w=ramp(1494,1474,z)*ramp(1459,1469,z)*ramp(27,12,abs(x))*ramp(-48,-66,y)
        change[:,1]=w*(1.85*np.exp(-((y+90)/8)**2))
        change[:,2]=w*(-1.28*np.exp(-((y+73)/11)**2)+.25*np.exp(-((y+91)/6)**2))
    move(o,v,change)
    if o.name=='QY_Head_H35':
        # Recover the cheek plane through the under-ear texture transition.
        ids=loops(m)
        t=norm(m)
        pick=ramp(31,47,abs(x))*ramp(70,53,abs(x))*ramp(-61,-31,y)*ramp(18,1,y)*ramp(1472,1491,z)*ramp(1528,1508,z)
        side=unit(np.stack([x,y-10,-11+0*x],1))
        n=pick[ids,None]
        m.normals_split_custom_set(unit(t*(1-n)+side[ids]*n).tolist())
        m.update()

def attach(zones,objects):
    table=json.loads((root/'Assembly/FaceP1/Zones.json').read_bytes())
    original=np.load(root/'Assembly/FaceP1/Zones.npz')
    for n in table:
        m=objects[n].data
        assert not m.uv_layers.get('Zone02')
        src=m.uv_layers.active
        before=base['uv'](m)
        assert src.name=='UVMap'
        ix=zones[n+'_faces']
        assert np.array_equal(ix,original[n+'_faces'])
        dst=m.uv_layers.new(name='Zone02',do_init=False)
        a=np.zeros((len(m.polygons),3,2),'f')
        a[ix]=zones[n]
        dst.data.foreach_set('uv',np.ascontiguousarray(a/2048,'f').ravel())
        m.uv_layers.active=dst
        assert np.array_equal(base['uv'](m).reshape(-1,3,2)[ix],zones[n])
        m.uv_layers.active=m.uv_layers['UVMap']
        assert np.array_equal(before,base['uv'](m))
        mask=m.color_attributes.new(name='InspectZone',type='BYTE_COLOR',domain='CORNER')
        co=np.zeros((len(m.polygons),3,4),'f')
        co[ix]=1.
        mask.data.foreach_set('color',co.ravel())

def callbacks():
    # Measure the source seam coordinates once before the first per-part change.
    shifts=anchor()
    def prepare(o):
        base['prep'](o)
        touch(o,shifts)
    return prepare,base['color']

if __name__=='__main__':
    import sys
    pack=np.load(Path(sys.argv[-3]))
    source=(root/'face_proof.py').read_text(encoding='utf8')
    exec(source.split('\nsetup()\n')[0].replace("n.uv_map='Zone'","n.uv_map='Zone02'").replace("out/'Portrait.blend'","out/'Portrait02.blend'").replace("'ART29_FaceP1'","'ART29_Zone02'").replace("'FaceP1'","'Zone02'"))
    setup()
    shifts=anchor()
    revise()
    for o in meshes:touch(o,shifts)
    attach(pack,obs)
    shots=[('Front',0,0,None),('Up',0,0,-16),('UpL',0,38,-16),('UpR',0,-38,-16),('Down',0,0,16),('Eyes',6,38,None),('Arm',0,0,None)]
    counts={}
    for mode in ['Check','Base','Normal','Lit']:
        surface(mode)
        for tag,j,angle,tilt in shots:
            if mode!='Lit' and tag not in ('Arm','Front','Up'):continue
            render(tag,mode,j,angle,tilt,tag=='Arm')
            if mode=='Lit':
                dep=bpy.context.evaluated_depsgraph_get()
                def tree(n):return BVHTree.FromObject(obs['QY_'+n],dep)
                counts[tag]={}
                for n in ['Cord_L','Cord_R']:
                    t=tree(n)
                    counts[tag][n]={a:len(t.overlap(tree(a))) for a in ['Neck','Tunic','Collar','Ring','Head_H35']}
    (out/'contact.json').write_text(json.dumps(counts,indent=1)+'\n',encoding='utf8')
    pose(0)
    export_study()
    print(counts)
