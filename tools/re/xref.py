import struct,sys
d=open('gx8112.bin','rb').read(); B=0x1c000
tgt=int(sys.argv[1],0)
# literal pool words equal to tgt
for i in range(0,len(d)-3,4):
    if struct.unpack('>I',d[i:i+4])[0]==tgt: print(hex(i+B))
