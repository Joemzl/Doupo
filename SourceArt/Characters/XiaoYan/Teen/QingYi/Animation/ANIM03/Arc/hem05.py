"""PM-28. Verify the archived shot ranges, then compare the logged pose, not rendered cloth."""
from pathlib import Path
import csv, hashlib, re, sys
from PIL import Image
from rim import base, out, read, dist, flat
h=base/'Hem05'
shots={
 'Run':('39ade3c39c1b42da90524235fc514cd5',960,[(5,31),(65,91),(140,170),(491,506),(671,686)]),
 'Step':('1044ffe5c9ff49a28414153d815231ab',360,[(4,32),(64,92),(244,272),(304,332)]),
 'Side':('4f18770f839e4c79819a9906d9ba56e3',360,[(24,40),(84,100),(144,160),(204,220),(242,294),(302,354)])}
def extract(log,token):
 return {int(i):s for i,s in re.findall('M1'+token+r' frame=(\d+) ([^\r\n]+)',log)}
def run():
 table=[]
 for g,(rid,n,spans) in shots.items():
  f=h/(g+'.log')
  log=f.read_text('utf8',errors='ignore')
  proof=(h/(g+'.txt')).read_text('utf8',errors='ignore')
  old=(base/'Wear06'/('Wear30.log' if g=='Run' else g+'30.log')).read_text('utf8',errors='ignore')
  build='f63ece0126602495b121c9d629ecda4a2c845424'
  for s in (log,proof):
   assert s.count(f'M1Run build={build} run={rid} fps=30 ')==1
   assert re.search('M1Start .*run='+rid,s)
   assert f'M1Result PASS tutorial=0 free=0 rounds={n//60} frames={n} ' in s
  assert f'M1Inputs build={build} run={rid} dirty=0' in proof and 'M1EngineExit mode=Court code=0' in proof
  assert 'M1BuildProof run='+rid in proof
  assert re.findall('M1Trial skin=(.*)',log)==['SK_QY_FitB03f run=02 start=01 stop=02 pass=1']
  assert 'M1Trial skin=SK_QY_FitB03b run=02 start=01 stop=02 pass=1' in old
  z=read(f)
  assert set(z)==set(range(n))
  seq=[j for a,b in spans for j in range(a,b+1)]
  assert sorted(p.name for p in (h/g).glob('*.png'))==[f'M1_{i:05}.png' for i in seq]
  for token in ['Bones','Sole']:
   a,b=extract(log,token),extract(old,token)
   assert set(a)==set(b)==set(z)
   changes=[i for i in a if a[i]!=b[i]]
   print(g,token,len(changes),changes[:4])
  digest=hashlib.sha256()
  for j in seq:
   p=h/g/f'M1_{j:05}.png'
   with Image.open(p) as image:
    assert image.size==(1280,720)
    image.verify()
   digest.update(hashlib.sha256(p.read_bytes()).digest())
  print(g,len(seq),digest.hexdigest())
  for a,b in spans:
   assert z[a]['r']==z[b]['r']
   for i in range(a,b+1):
    t=z[i]
    prev=z[i-1]
    assert prev['r']==t['r']
    table.append([g,i,t['r'],*[round(dist(t[k],prev[k]),3) for k in ['p','ballL','ballR']],
     t['leftZ'],t['rightZ'],int(flat(t,'left')),int(flat(t,'right')),round(dist(t['ballL'],t['ballR']),3)])
  for a,b in {'Run':[(158,160)],'Step':[(6,7),(246,247)],'Side':[(25,26),(25,28),(242,244),(302,304),(287,290),(347,350)]}[g]:
   print(g,a,b,*[round(dist(z[a][k],z[b][k]),3) for k in ['p','ballL','ballR']])
 with (out/'hem05.csv').open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n')
  w.writerow(['take','frame','round','bodyStep','ballLStep','ballRStep','soleL','soleR','flatL','flatR','span'])
  w.writerows(table)
if __name__=='__main__':run()
