"""Optional pelvis-only correction. No edits to bones, base actions or engine."""
def measure(a,b,w,j):
 vs=pose(a,b,w,j)
 idx=int(j//18)%2
 p=P['foot_l' if idx else 'foot_r'].head.copy()*100
 p.z=0
 return p,min(vs[k].co.z for k in soles[idx])*100,min(vs[k].co.z for k in soles[1-idx])*100

def solve(a,b,w):
 direction=dirs[a].lerp(dirs[b],w).normalized()
 samples=[measure(a,b,w,j) for j in range(36)]
 offsets=[V() for _ in range(36)]
 for start in (0,18):
  anchor=samples[start+3][0]
  for i in range(7):
   foot,floor,_=samples[start+i]
   shift=anchor-direction*((i-3)*10)-foot
   shift.z=-floor
   offsets[start+i]=shift
 # Passive airborne foot: bridge the stance offsets with smoothstep.
 for start in (6,24):
  for i in range(1,12):
   u=i/12
   shift=offsets[start].lerp(offsets[(start+12)%36],u*u*(3-2*u))
   shift.z=max(shift.z,-min(samples[start+i][1:]))
   offsets[start+i]=shift
 return offsets
def ue(v):return [round(x,5) for x in (-v.y,-v.x,v.z)]
def phase(coeffs,w,j):
 def sample(k):
  c0,c1,c2=coeffs[k%36]
  return (c0+c1*(w-.5)+c2*(w-.5)**2)*(w*(1-w))
 return sample(int(j)).lerp(sample(int(j)+1),j-int(j))
data={'units':'UE cm, component space: forward/right/up','period':.6,'fps':60,'pairs':{}}
stats={}
for a in ('Forward','Back'):
 for b in ('Left','Right'):
  pair=a+'_'+b
  probes=[solve(a,b,w) for w in (.25,.5,.75)]
  coeffs=[]
  for left,mid,right in zip(*probes):
   c0=mid*4
   c1=(right-left)*(2/.1875)
   c2=((right+left)*(.5/.1875)-c0)*16
   coeffs.append([c0,c1,c2])
  data['pairs'][pair]=[[ue(v) for v in row] for row in coeffs]
  stats[pair]={}
  for iw in range(1,8):
   w=iw/8
   direction=dirs[a].lerp(dirs[b],w).normalized()
   slip=[];zmin=[];zmax=[];adjust=[]
   for tick in range(73):
    j=tick/2
    offset=phase(coeffs,w,j)
    adjust.append(offset.length)
    foot,floor,other=measure(a,b,w,j)
    zmin.append(min(floor,other)+offset.z)
    if j%18<=6:
     zmax.append(floor+offset.z)
     foot+=offset
     if j%18==0:anchor=foot.copy()
     delta=foot-anchor+direction*(10*(j%18))
     delta.z=0
     slip.append(delta.length)
   stats[pair][str(w)]=dict(stance_xy_error_cm=round(max(slip),4),min_z_cm=round(min(zmin),4),
          support_z_max_cm=round(max(zmax),4),max_offset_cm=round(max(adjust),4))
  print(pair,stats[pair]['0.5'],flush=True)
(here/'pelvis.json').write_text(json.dumps(data,separators=(',',':'))+'\n','utf8')
(here/'offset_checks.json').write_text(json.dumps(stats,indent=2)+'\n','utf8')
