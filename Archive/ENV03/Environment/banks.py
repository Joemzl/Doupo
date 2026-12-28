"""UE06. Independent checks and source coordinates for periodic, upright mountain material."""
import numpy as np

def forest_coords(y,theta,k):
    # y is the local atlas height, 0 to 1. Fixed direction per column.
    # Vertical margins accommodate the offset without sampling outside rows 438:683.
    source_y=10+224*y+4*np.sin(theta*5+.93*k)+3*np.sin(theta*11+1.34*k)
    source_x=(theta/(2*np.pi)+.5)*2172*(k+2)+213*k
    assert source_y.min()>1 and source_y.max()<243
    return source_x.astype('f'),source_y.astype('f')

def fog_planes(theta,k):
    # Two heights in UE metres. Never driven by the local peaks.
    center=[-1.91,-.78,.85][k]+.34*np.sin(2*theta+1.7*k)+.22*np.cos(3*theta-.79*k)
    drift=.51+.29*np.cos(4*theta+1.19*k)+.19*np.sin(7*theta+.27*k)
    return center,drift

def blend_zones(theta):
    # Clockwise from -Y. Shared width at both joins with the rear. Sum always one.
    deg=np.degrees(theta)%360
    def ramp(a,b):
        t=np.clip((deg-a)/(b-a),0.,1.)
        return t*t*(3-2*t)
    r=ramp(50,59.4)-ramp(110,125)
    b=ramp(110,125)-ramp(235,250)
    l=ramp(235,250)-ramp(300.6,310)
    return np.stack([1-r-b-l,r,b,l],-1)
