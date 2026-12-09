# Go's COFF resource linker drops local-label addends; set the two resource RVAs.
from pathlib import Path
import struct,sys
p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'Mesa3D.exe';b=bytearray(p.read_bytes());u16=lambda o:struct.unpack_from('<H',b,o)[0];u32=lambda o:struct.unpack_from('<I',b,o)[0];pe=u32(60);n=u16(pe+6);start=pe+24+u16(pe+20)
for i in range(n):
 s=start+40*i
 if b[s:s+8].rstrip(b'\0')==b'.rsrc':
  va,raw=u32(s+12),u32(s+20);png=bytes(b).find(b'\x89PNG\r\n\x1a\n',raw);assert png==raw+160;size=u32(raw+132);group=(png+size+3)&~3;assert b[group:group+6]==b'\0\0\1\0\1\0';struct.pack_into('<I',b,raw+128,va+png-raw);struct.pack_into('<I',b,raw+144,va+group-raw);p.write_bytes(b);break
else:raise RuntimeError('resource section missing')
