"""ART27 04/05. Bake selected body bands into the three existing, independently occluding A01 meshes."""
import cv2
import numpy as np
from banks import blend_zones

# Source annotations at 1080 x 360. Each pair describes rock start and dark forest line.
# Keep separate half textures for 05, including filtering at its cut.
profiles=[
    (50,125,[0,45,98,137,181,225,268,309,345,381,427,481,540],
     [105,90,80,86,105,131,127,146,163,182,191,222,234],
     [195,212,231,245,227,241,232,243,222,233,243,257,239]),
    (110,250,[0,45,77,120,140,155,180,222,235,245,270,317,329,389,432,490,575,631,685,751,810,865,949,1031,1080],
     [92,79,58,47,53,90,105,102,108,148,143,156,166,167,171,158,168,153,164,145,131,116,103,92,91],
     [190,214,221,247,233,213,239,247,251,237,257,247,260,248,268,248,267,250,265,236,210,239,213,228,216]),
    (235,310,[0,51,95,134,163,187,228,270,331,374,413,480,540],
     [229,201,185,177,170,131,121,115,110,104,101,105,113],
     [250,262,255,256,225,239,215,232,205,215,185,194,191])
]

def sections(reference):
    rear=reference('Rear','8510302151c9678f517504a89f2d345826e21f1378574c97f5b9574d95d9eafb')
    flank=reference('Flanks','d2baebe58f069e06c5ba63f6c3f407d7734d529ab59e9754092ec0745e1781c5')
    assert rear.shape==flank.shape==(724,2172,3)
    return flank[:,:1086].copy(),rear,flank[:,1086:].copy()

def project_sides(col,k,theta,z,images):
    deg=np.degrees(theta)%360
    z=np.broadcast_to(z,(len(z),len(theta)))
    weights=blend_zones(theta)
    # Height scales in m. Smoothly extend the narrow saddle with the original shading.
    for j,(src,(start,end,x,ridge,grove)) in enumerate(zip(images,profiles),1):
        take=np.where(weights[:,j]>1e-8)[0]
        order=take[np.argsort(deg[take])]
        u=(deg[order]-start)/(end-start)
        # +/-180 are intentionally the same end texel of the closed atlas.
        assert np.count_nonzero(np.diff(u)==0)==int(j==2)
        assert (np.diff(u)>=0).all() and u.min()>=0 and u.max()<=1
        start_y=np.interp(u*x[-1],x,ridge)
        tree_y=np.interp(u*x[-1],x,grove)
        gap=tree_y-start_y
        cut=start_y+.53*gap
        lo=[tree_y-5,cut,start_y][k]
        hi=[tree_y+85,tree_y-6,cut][k]
        # Fixed world-height projection with a low-frequency offset, never warp to the mesh peaks.
        datum=[268.,205.,184.][k]
        v=datum+.36*(lo[None,:]-[233.,174.,146.][k])-z[:,order]*[17,11,8.25][k]
        assert np.diff(v,axis=0).min()>=-1e-5
        yy=np.clip(v,lo,hi)
        sx=np.broadcast_to(u*(src.shape[1]-1),v.shape).astype('f')
        sy=(yy*(src.shape[0]-1)/360).astype('f')
        assert sx.min()>=0 and sx.max()<src.shape[1] and sy.min()>0 and sy.max()<src.shape[0]
        rgb=cv2.remap(src,sx,sy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        # Hold dark forest gaps. Use the same air colour as the source basin on distant layers.
        tint=np.array([[15,30,52],[28,50,85],[52,96,140]],'f')[k]
        colour=rgb*[.80,.76,.63][k]+tint*.49
        fade=np.clip(np.minimum(v-lo+2,hi-v)/12,0,1)
        # Composite as a partition of unity, with front left to its original far projection.
        alpha=fade*weights[order,j]*[.84,.91,.94][k]
        yield order,alpha.astype('f')[:,:,None],colour

def enrich(col,k,theta,z,images):
    merged=col.copy()
    for idx,w,source in project_sides(col,k,theta,z,images):
        merged[:,idx]+=w*(source-col[:,idx])
    return merged
