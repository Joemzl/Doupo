"""Keep only a complete, CRC-checked PNG. UE may leave trailing allocation bytes."""
import struct,zlib

def finish(path):
    with path.open("r+b") as stream:
        if stream.read(8)!=b"\x89PNG\r\n\x1a\n":
            raise ValueError(str(path))
        while True:
            length,tag=struct.unpack(">I4s",stream.read(8))
            if length>32*1024*1024:
                raise ValueError(str(path))
            payload=stream.read(length)
            if len(payload)!=length or zlib.crc32(tag+payload)!=struct.unpack(">I",stream.read(4))[0]:
                raise ValueError(str(path))
            if tag==b"IEND":
                if length:raise ValueError(str(path))
                stream.truncate()
                return
