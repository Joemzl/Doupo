"""ANIM-03. Time in combat seconds, metres. Pure Python, no Blender dependency."""
import math
D=.28
J=.55
H=D/17
A=.09
B=.18
V=4.5/(B-(A+H)/2+(D-B)/2)
def clamp(u):return min(1,max(0,u))
def ease(u):
    u=clamp(u)
    return u*u*(3-2*u)
def area(u):
    u=clamp(u)
    return u**3*(1-.5*u)
def distance(t):
    if t<A:return V*(A-H)*area((t-H)/(A-H))
    if t<B:return V*(t-(A+H)/2)
    return 4.5-V*(D-B)*area((D-t)/(D-B))
def speed(t):return V*ease(min((t-H)/(A-H),(D-t)/(D-B)))
def jump(t):
    u=clamp(t/J)
    return 3.6*u*(1-u)
if __name__=='__main__':
    import csv,pathlib
    folder=pathlib.Path(__file__).parent
    for hz in (30,60,120):
        with (folder/f'path{hz}.csv').open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['tick','t_s','dodge_cm','delta_cm','speed_cm_s','jump_z_cm','phase','invulnerable','perfect'])
            prev=0
            for i in range(math.ceil(J*hz)+1):
                t=i/hz
                d=distance(t)
                w.writerow([i,round(t,7),round(100*d,5),round(100*(d-prev),5),round(100*speed(t),4),round(100*jump(t),5),
                            'push' if t<=D*3/17 else 'flight' if t<D*14/17 else 'plant' if t<D else 'exit',int(t<.25),int(t<.20)])
                prev=d
            assert prev==4.5
    for t in (0,D*2/17,D*3/17,A,B,D*14/17,D*15/17,.25,D):
        print(t,distance(t),speed(t))
