import sys,struct
d=open(sys.argv[1],'rb').read();B=0x1c000
lo,hi=int(sys.argv[2],0),int(sys.argv[3],0)
for i in range(0,len(d)-1,2):
    h=struct.unpack('>H',d[i:i+2])[0]
    if h&0xf800==0xa000:
        a=i+B;t=((a+4)&~3)+(h&0xff)*4
        if lo<=t<=hi: print('adr at',hex(a),'->',hex(t))
