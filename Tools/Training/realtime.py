"""Encode one UE viewport. Use the render callback's real timestamps, with no synthetic frames."""
import hashlib
import json
import re
import statistics
import sys
from fractions import Fraction
from pathlib import Path

import av
import numpy as np


def check(cond, message):
    if not cond:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


log = Path(sys.argv[1])
text = log.read_text(encoding='utf-8-sig', errors='replace')


def rows(kind):
    for line in re.findall('LogTemp: Display: M1'+kind+' (.*)', text):
        yield dict(re.findall(r'(\w+)=([^ ]+)', line))


run, = rows('Run')
token = run['run']
hz = int(run['fps'])
check(run['fixed']=='0' and run['nullrhi']=='0' and hz in (30,60) and
      re.fullmatch('[0-9a-f]{32}',token) and '-M1RunId='+token in text, 'wrong run or timing')
surface, = rows('Surface')
w,h = int(surface['width']),int(surface['height'])
sim = list(rows('Realtime'))
views = list(rows('Video'))
events = list(rows('Event'))
end = list(rows('Recorder'))[-1]
check(end['saved']=='1' and int(end['written'])==len(views)>0, 'incomplete file')
check([int(s['frame']) for s in sim]==list(range(len(sim))), 'game clock discontinuity')
ids = [int(v['frame']) for v in views]
check(ids==sorted(set(ids)) and ids[-1]<len(sim), 'invalid render mapping')
raw = log.with_name(token+'.raw')
size = w*h*4
check(raw.stat().st_size==size*len(views), 'invalid readback size')
origin, = rows('Origin')
proof, = rows('Raw')
expected = proof['sha256'].lower()
check(origin['run']==proof['run']==token and int(proof['frames'])==len(views)
      and int(proof['bytes'])==size*len(views) and digest(raw)==expected, 'wrong capture or session')
encoded = hashlib.sha256()
present = [float(v['present']) for v in views]
check(all(b>a for a,b in zip(present,present[1:])), 'timestamp discontinuity')
dest = log.with_name('Realtime-'+str(hz)+'-'+token+'.mp4')
mapping = dest.with_suffix('.csv')
time_base = Fraction(1,90000)
with av.open(str(dest),'w',options={'movflags':'+faststart'}) as out, raw.open('rb') as source, mapping.open('w',encoding='utf-8') as table:
    stream = out.add_stream('libx264',rate=hz)
    stream.width,stream.height,stream.pix_fmt = w,h,'yuv420p'
    stream.codec_context.time_base = time_base
    stream.time_base = time_base
    stream.options = {'crf':'17','preset':'fast','bf':'0','threads':'4'}
    table.write('video_index,frame,round,game_start,delta,wall,present,pts_90k,run,time_base,raw,offset,bytes,sha256\n')
    for i,v in enumerate(views):
        check(int(v['index'])==i,'video index')
        buf=source.read(size)
        check(len(buf)==size,'partial viewport')
        encoded.update(buf)
        if surface['format'] in ('B8G8R8A8','R8G8B8A8'):
            pixels=np.frombuffer(buf,np.uint8).reshape(h,w,4)
            fmt='bgra' if surface['format']=='B8G8R8A8' else 'rgba'
        elif surface['format']=='A2B10G10R10':
            words=np.frombuffer(buf,'<u4').reshape(h,w)
            pixels=np.stack([(words>>k).astype(np.uint8) for k in (2,12,22)],axis=-1)
            fmt='rgb24'
        else:
            raise ValueError(surface['format'])
        frame=av.VideoFrame.from_ndarray(pixels,format=fmt)
        frame.time_base=time_base
        frame.pts=round((present[i]-present[0])*90000)
        s=sim[ids[i]]
        table.write(f"{i},{ids[i]},{s['round']},{s['at']},{s['delta']},{s['wall']},{v['present']},{frame.pts},{token},1/90000,{raw.name},{i*size},{size},{hashlib.sha256(buf).hexdigest()}\n")
        for packet in stream.encode(frame):
            out.mux(packet)
    for packet in stream.encode():
        out.mux(packet)

check(encoded.hexdigest()==expected,'capture changed during encoding')
with av.open(str(dest)) as probe:
    times=[float(p.pts*p.time_base) for p in probe.demux(video=0) if p.pts is not None]
    check(len(times)==len(views) and all(abs(t-(pt-present[0]))<.00002 for t,pt in zip(times,present)), 'video PTS mismatch')


def measure(samples):
    if not samples:
        return {}
    return dict(intervals=len(samples),fps=len(samples)/sum(samples),avgMs=1000*statistics.mean(samples),
                p95Ms=1000*sorted(samples)[int(.95*(len(samples)-1))],maxMs=1000*max(samples),
                slowIntervals=sum(x>1.5/hz for x in samples))


def section(number):
    part = [s for s in sim if not number or int(s['round'])==number]
    clocks = [float(s['delta']) for s in part]
    wall = [float(s['wall']) for s in part[1:]]
    frames = [int(s['frame']) for s in part]
    ts = [t for t,f in zip(present,ids) if frames[0]<=f<=frames[-1]]
    return dict(first=frames[0],last=frames[-1],wall=measure(wall),delta=measure(clocks),
                present=measure([b-a for a,b in zip(ts,ts[1:])]),gameSeconds=sum(clocks),
                playbackSpeed=sum(clocks[1:])/(ts[-1]-ts[0]) if len(ts)>1 else None,
                events=[e for e in events if int(e['round'])==number])


missing=sorted(set(range(len(sim)))-set(ids))
bindings=dict(run=token,build=run['build'],receipt=origin['receipt'],hz=hz,width=w,height=h,
              frames=len(ids),first=ids[0],last=ids[-1],rawSHA256=expected,logSHA256=digest(log),
              csvSHA256=digest(mapping),mp4SHA256=digest(dest))
report=dict(bindings=bindings,run=run,surface=surface,recorder=end,missing=missing,whole=section(0),
            rounds={str(i):section(i) for i in sorted({int(s['round']) for s in sim})})
dest.with_suffix('.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(dest)
print('M1Realtime',report['whole'],'missing',len(missing))
check('M1Result PASS' in text and not missing and end['rejected']=='0' and end['pending']=='0','check event or frame loss')
check([(e['round'],e['hits'],e['damage']) for e in events if e['event']=='Chain'] ==
      [('1','5','185')]+[(n,'2','85') for n in '345'],'unexpected chain results')
