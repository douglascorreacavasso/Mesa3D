 .section .rsrc,"dr"
root:
.long 0,0
.short 0,0,0,2
.long 3,0x80000000+(icons-root),14,0x80000000+(groups-root)
icons:
.long 0,0
.short 0,0,0,1
.long 1,0x80000000+(ilang-root)
groups:
.long 0,0
.short 0,0,0,1
.long 1,0x80000000+(glang-root)
ilang:
.long 0,0
.short 0,0,0,1
.long 1033,ientry-root
glang:
.long 0,0
.short 0,0,0,1
.long 1033,gentry-root
ientry:
.rva idata
.long iend-idata,0,0
gentry:
.rva gdata
.long gend-gdata,0,0
.balign 4
idata:
.incbin "icon.png"
iend:
.balign 4
gdata:
.incbin "group.bin"
gend:
