import struct,sys
d=open(sys.argv[1],'rb').read();B=0x1c000
tg=[int(x,0) for x in sys.argv[2:]]
for i in range(0,len(d)-1,2):
    h=struct.unpack('>H',d[i:i+2])[0]
    if h&0xf800==0x4800:
        a=i+B; t=((a+4)&~3)+(h&0xff)*4
        if t in tg: print(hex(t),'loaded at',hex(a))
