"""Check the exact number of PNGs, each chunk's CRC and EOF, and fully decode each movie."""
import subprocess,hashlib,zlib,struct,json,os
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[3]/"Saved/TA10/BWear/Wear/Review02"
report={}
counts=dict(H=240,R=156,B=45,D=27,S=45)
if os.getenv("TA10_PANTS")=="1":
    import runpy
    root=root.with_name("Review03"+runpy.run_path(str(Path(__file__).with_name("wear_variant.py")))["revision"]())
    counts["P"]=96
for k,n in counts.items():
    assert sorted(root.glob(k+"[0-9][0-9][0-9].png"))==[root/f"{k}{i:03}.png" for i in range(n)]
    digest=hashlib.sha256()
    for i in range(n):
        path=root/f"{k}{i:03}.png"
        data=path.read_bytes()
        assert data[:8]==b"\x89PNG\r\n\x1a\n"
        at=8
        while True:
            size,tag=struct.unpack_from(">I4s",data,at)
            end=at+size+12
            assert end<=len(data) and zlib.crc32(data[at+4:end-4])==struct.unpack_from(">I",data,end-4)[0],path
            at=end
            if tag==b"IEND":
                assert not size and at==len(data),path
                break
        with Image.open(path) as im:
            im.load()
            assert im.size==(768,768)
            digest.update(im.tobytes())
    movie=root/(k+".mp4")
    for name in (k+"%03d.png",movie.name):
        cmd=["ffmpeg","-v","error","-xerror","-threads","4","-i",str(root/name),"-progress","pipe:1","-f","null","-"]
        result=subprocess.check_output(cmd,text=True)
        assert int(result.rsplit("frame=",1)[-1].splitlines()[0])==n
    report[k]=dict(frames=n,pixels_sha256=digest.hexdigest(),mp4_sha256=hashlib.sha256(movie.read_bytes()).hexdigest())
    print(k,n,flush=True)
(root/"checked.json").write_text(json.dumps(report,indent=2))
