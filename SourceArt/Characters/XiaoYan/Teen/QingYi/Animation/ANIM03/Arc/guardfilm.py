import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from softproof import *
from film import target,camera,frame
target()
camera(4.48,87,-132,1.4,.90)
for i in range(111):
    for ver in (0,1):
        combo(min(i/60,1.83),ver)
        frame(f'guard{ver}_',i)
