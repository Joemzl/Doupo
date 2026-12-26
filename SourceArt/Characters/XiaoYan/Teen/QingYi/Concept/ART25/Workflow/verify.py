"""Read-only verification, Python 3.10+ and Pillow. No workshop interaction."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageChops

def check(ok,msg):
    if not ok:
        raise ValueError(msg)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify(folder,src,concept,version):
    file=folder/'manifest.json'
    m=json.loads(file.read_text(encoding='utf8'))
    script=Path(__file__).with_name('render.py')
    check(hashlib.sha256(script.read_text(encoding='utf8').encode()).hexdigest()==m['renderer_lf_sha256'],'different renderer')
    check(m['version']==version and m['source']==src.name and m['source_sha256']==sha(src),'wrong model version/hash')
    check(m['concept']==concept.name and m['concept_sha256']==sha(concept),'wrong concept')
    dirs={'main_view':[0,-1,0],'back_view':[0,1,0],'left_view':[1,0,0],'right_view':[-1,0,0]}
    groups=m['sets']
    check(m['ports']==list(dirs) and set(groups)=={'Full','Head','Hair','EyeCheck'},'wrong port order/groups')
    check(set(groups['Hair']['parts']) < set(groups['Head']['parts']) < set(groups['Full']['parts']),'parts')
    check(groups['EyeCheck']['parts']==groups['Head']['parts'],'eye check parts')
    check(all(groups[k][v]==groups['Head'][v] for k in ['Hair','EyeCheck'] for v in ('center','ortho_scale')),'crop drift')
    marker=groups['Full']['views']
    sign=1 if m['side']=='left' else -1
    check(sign*(marker['main_view']['marker_u']-.5)>0 and sign*(marker['back_view']['marker_u']-.5)<0,'marker')
    files={file}
    colors=set()
    hashes=set()
    for name,group in groups.items():
        ports=['left38','right38'] if name=='EyeCheck' else list(dirs)
        check(list(group['views'])==ports,'port mismatch')
        edges=[]
        for port,item in group['views'].items():
            if port in dirs:
                check(item['camera_direction_from_center']==dirs[port],'wrong view')
            path=folder/name/(port+'.png')
            check(item['file']==path.relative_to(folder).as_posix(),'wrong path')
            check(not path.is_symlink() and sha(path)==item['sha256'],'hash mismatch '+str(path))
            check(item['sha256'] not in hashes,'duplicate image')
            hashes.add(item['sha256'])
            files.add(path)
            with Image.open(path) as im:
                n=m['size']
                check(im.mode=='RGB' and im.format=='PNG' and im.size==(n,n),'format mismatch')
                bg=im.getpixel((0,0))
                colors.add(bg)
                box=ImageChops.difference(im,Image.new('RGB',im.size,bg)).getbbox()
                check(box and min(box[0],box[1],n-box[2],n-box[3])>=n*.02,'edge clipping')
                edges.append((box[1],box[3]-1))
                print(name,port,box)
        check(all(max(v)-min(v)<=2 for v in zip(*edges)),'vertical drift')
    check(len(colors)==1 and len(set(next(iter(colors))))==1,'background drift')
    check({p for p in folder.rglob('*') if p.is_file()}==files,'foreign files')
    print('PASS',len(hashes),'unique images, background',colors)
    return m

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('source',type=Path)
    p.add_argument('concept',type=Path)
    p.add_argument('version')
    a=p.parse_args()
    verify(a.folder,a.source,a.concept,a.version)
