"""Shared selector for the staged FitB trials in Blender, Unreal Python and CPython."""
import os

def revision():
    keys=("TA10_PANTS","TA10_SIDEFIT","TA10_INNER","TA10_HEM05","TA10_LINER")
    flags=[os.getenv(k)=="1" for k in keys]
    if flags!=sorted(flags,reverse=True):
        raise ValueError("Missing prerequisite trial setting: "+str(dict(zip(keys,flags))))
    return "abcdef"[sum(flags)]
