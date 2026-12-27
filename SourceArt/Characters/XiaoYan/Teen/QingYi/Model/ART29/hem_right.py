"""Optional right-front cloth shape replacement. No new control, no pose or skin edits."""
from pathlib import Path
import hashlib
import numpy as np

KEYS=('Lift20_R','Lift40_R','Lift60_R','Lift80_R','Lift100_R','Spread_R')

def r(x,a,b):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def sculpt(key,x0):
    x,y,z=x0.T
    d=np.zeros_like(x0)
    if key=='Spread_R':
        side=r(-x,55,145)*r(1040-z,0,170)
        d[:,1]=side*4+r(985-z,0,150)*r(x,-116,-58)*r(x,12,-33)*20
        d[:,2]=-r(980-z,0,155)*r(x,-145,-104)*r(x,12,-24)*16
        d[:,0]=side*3
        d[:,2]+=r(973-z,0,110)*r(-x,90,130)*r(-y,90,125)*31
        return d
    if not key.startswith('Lift') or not key.endswith('_R'):return d
    a=int(key[4:-2])
    hem=r(1025-z,0,213-.33*np.clip(-x,0,148))
    bottom=r(940-z,0,130)
    high=r(a,55,96)
    arc=r(-x,-29,62)
    free=r(-x,76,145)
    inner=r(x,-60,10)*r(x,84,0)
    amt={20:26,40:67,60:88,80:106,100:109}[a]
    d[:,2]=-hem*arc*amt+bottom*inner*high*40
    d[:,1]=hem*(inner*(6+high*82)+arc*(-6))
    d[:,0]=-hem*free*high*32+hem*inner*high*9
    right=r(-x,20,68)
    # Keep dart above the raised thigh and release the outer corner.
    pocket=r(1043-z,0,99)*r(z,824,939)*right
    d[:,2]-=pocket*np.interp(a,[20,40,60,80,100],[12,36,51,55,23])
    d[:,1]+=pocket*7+bottom*r(-x,-2,80)*(19-6*high)
    d[:,1]+=high*hem*r(x,-73,-20)*r(x,49,-7)*14
    d[:,2]+=high*hem*r(x,0,39)*r(x,102,55)*20
    d[:,2]+=high*hem*r(-x,56,113)*19
    d[:,0]-=high*hem*r(-x,-2,28)*20
    d[:,2]-=bottom*r(-x,-1,85)*13
    d[:,2]-=hem*arc*r(a,48,75)*(1-r(a,80,100))*29
    d[:,1]+=r(a,60,80)*(r(x,-25,30)*r(992-z,0,76)*19+r(x,36,92)*r(940-z,0,68)*15)
    return d


def read_key(k):
    p=np.empty((len(k.data),3),np.float32)
    k.data.foreach_get('co',p.ravel())
    return p


def signature(obj):
    mesh=obj.data
    loops=np.empty(len(mesh.loops),'<i4')
    mesh.loops.foreach_get('vertex_index',loops)
    return hashlib.sha256(loops.tobytes()+read_key(mesh.shape_keys.key_blocks['Basis']).tobytes()).hexdigest()


def export_trial(obj,rest,path):
    assert obj.name=='QY_FrontFlap' and rest.shape==(7205,3)
    # Base coordinate array is the immutable TA input before the panel rest bias.
    # Reference keys include TA wear_seam soft + relief, but no wear_p1 change/adjust.
    values={}
    for name in KEYS:
        k=obj.data.shape_keys.key_blocks[name]
        src=read_key(k)
        d=sculpt(name,rest)
        assert np.all(d[rest[:,2]>=1043]==0)
        values[name]=(src+d*.001).astype('<f4')
    np.savez_compressed(path,signature=signature(obj),**values)


def replace_trial(obj,path):
    """Replace six existing keys in a disposable TA copy. Absolute vertex coordinates, metres."""
    assert obj.name=='QY_FrontFlap'
    keys=obj.data.shape_keys.key_blocks
    with np.load(Path(path),allow_pickle=False) as data:
        assert data['signature'].item()==signature(obj)
        values={name:data[name] for name in KEYS}
    for name,p in values.items():
        assert p.shape==(len(keys[name].data),3) and np.isfinite(p).all()
    for name,p in values.items():
        keys[name].data.foreach_set('co',p.ravel())
        assert np.array_equal(read_key(keys[name]),p)
    obj.data.update()
