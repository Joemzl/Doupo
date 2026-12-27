from pathlib import Path
import csv,re,hashlib
base=Path(__file__).resolve().parent
log=Path('../CL-12/Saved/CL12/Arc3.log')
cases={}
for row in csv.DictReader((base/'matrix.csv').open()):
    if row['alt']=='0' and row['case'] in ('single','turn','free','lock') or (row['case'].startswith('jump') and row['alt']=='0'):
        cases[(row['case'],int(row['start']),-int(row['angle']),int(row['i']))]=row

print(hashlib.sha256(log.read_bytes()).hexdigest())
for hz in [30,60,120]:
    data=[]
    for line in log.read_text('utf8',errors='ignore').splitlines():
        if f'M1C3 hz={hz} ' not in line:continue
        q=dict(re.findall(r'(\w+)=([-0-9.]+)',line))
        mode='lock' if int(q['lock']) else 'free'
        if float(q['jump'])>=0:mode='jump'+str(round(float(q['jump'])*1000))
        elif float(q['turn']) and mode=='free':mode='turn'
        elif int(q['punch'])>1:mode='single'
        key=(mode,int(q['start']),int(float(q['turn']) if mode=='turn' else q['angle']),int(q['punch']))
        p=cases[key]
        mask=sum(1<<j for j,label in enumerate(['Palm','Thumb','Index','Middle','Ring','Pinky']) if label in p['parts'].split('|'))
        if p['pass']!=q['hit'] or mask!=int(q['end']):print(key,mask,q['end'],p['pass'],q['hit'])
        data.append((key,p['pass']==q['hit'],mask==int(q['end']),p['r110']==q['sector']))
    print(hz,len(data),*[sum(row[j] for row in data) for j in (1,2,3)])
    assert len(data)==472 and all(all(row[1:]) for row in data)
