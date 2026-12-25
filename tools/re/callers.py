import struct,sys
d=open('gx8112.bin','rb').read();B=0x1c000
tgt=int(sys.argv[1],0)
def dec(i):
    h1=struct.unpack('>H',d[i:i+2])[0];h2=struct.unpack('>H',d[i+2:i+4])[0]
    if (h1&0xf800)==0xf000 and (h2&0xf800)==0xf800:
        off=((h1&0x7ff)<<12)|((h2&0x7ff)<<1)
        if off&0x400000: off-=0x800000
        return i+B+4+off
for i in range(0,len(d)-3,2):
    if dec(i)==tgt: print('bl at',hex(i+B))
# also literal pool refs to tgt|1
for j in range(0,len(d)-3,4):
    v=struct.unpack('>I',d[j:j+4])[0]
    if v in (tgt,tgt|1): print('literal at',hex(j+B))
