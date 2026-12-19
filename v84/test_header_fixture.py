"""Generate a temporary 3:1 test PNG, never published."""
import struct,zlib
from pathlib import Path
w,h=1200,400
def chunk(t,d):
    return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
row=b'\0'+bytes((15,35,70))*w
png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(row*h))+chunk(b'IEND',b'')
p=Path('v84/header.png')
assert not p.exists()
p.write_bytes(png)
