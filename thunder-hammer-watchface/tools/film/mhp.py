import gzip, json, struct, numpy as np
A= __import__('os').environ['FILM']+'/dl/ara3d-data/package/assets/'
def load(f):
    b=gzip.open(A+f).read(); assert b[:4]==b'MHP1'; n=struct.unpack('<I',b[4:8])[0]; h=json.loads(b[8:8+n].decode().rstrip('\0 ')); o=8+n; T={'Uint32Array':'<u4','Float32Array':'<f4','Uint16Array':'<u2','Int16Array':'<i2','Uint8Array':'u1','Int8Array':'i1','Int32Array':'<i4'}
    a={}
    for base in (o,(o+3)//4*4):
        try:
            for x in h['arrays']: a[x['name']]=np.frombuffer(b,T[x['type']],x['length'],base+x['offset'])
            break
        except ValueError: continue
    return h['meta'],a
