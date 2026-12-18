import struct,datetime,collections,hashlib
def u(x,i=0):return struct.unpack_from('<H',x,i)[0]
def l(x,i=0):return struct.unpack_from('<I',x,i)[0]
def pages(data):
    assert data[4:19]==b'Standard Jet DB' and data[20]==1 and len(data)%4096==0
    return [data[i:i+4096] for i in range(0,len(data),4096)]
def columns(p):
    n=u(p,45);off=63+12*l(p,51);j=off+25*n
    for i in range(n):
        a=p[off+25*i:off+25*(i+1)];size=u(p,j);name=p[j+2:j+2+size].decode('utf-16le');j+=2+size
        yield name,a[0],u(a,5),u(a,7),a[15],u(a,21),u(a,23)
def slots(p):
    end=4096
    for i in range(u(p,12)):
        v=u(p,14+2*i);start=v&0x1fff
        yield v>>13,p[start:end]
        end=start
def text(b):
    if b[:2]!=b'\xff\xfe':return b.decode('utf-16le')
    i=2;wide=False;out=[]
    while i<len(b):
        x=b[i:i+1+wide];i+=1+wide
        if not any(x):wide=not wide
        else:out.append(x.decode('utf-16le' if wide else 'latin1'))
    return ''.join(out)
def follow(p,v):
    return list(slots(p[v>>8]))[v&255][1]
def memo(p,b):
    size=l(b)&0x3fffffff
    if b[3]&128:x=b[12:]
    elif b[3]&64:x=follow(p,l(b,4))
    else:
        x=b'';ptr=l(b,4);seen=set()
        while ptr:
            assert ptr not in seen;seen.add(ptr)
            a=follow(p,ptr);ptr=l(a);x+=a[4:]
    assert len(x)==size,(size,len(x))
    return x
def rows(p,i,only=None):
    cols=list(columns(p[i]))
    for page,a in enumerate(p):
        if a[0]!=1 or l(a,4)!=i:continue
        for j,(flag,b) in enumerate(slots(a)):
            if flag&4:continue
            if flag&2:b=follow(p,l(b))
            assert not flag&1
            count=u(b);end=len(b)-(count+7)//8;mask=int.from_bytes(b[end:],'little')
            nv=u(b,end-2) if u(p[i],43) else 0
            out={'_page':page,'_slot':j}
            for k,t,num,var,f,pos,size in cols:
                if only and k not in only:continue
                v=None;present=bool(mask&(1<<num))
                if num<count and t==1:v=present
                elif num<count and present:
                    if f&1:x=b[2+pos:2+pos+size]
                    else:
                        assert var<nv,(i,k,var,nv)
                        ix=end-4-2*var;x=b[u(b,ix):u(b,ix-2)]
                    if t in (11,12) and x:x=memo(p,x)
                    if t in (2,3,4):v=int.from_bytes(x,'little',signed=t!=2)
                    elif t==8:v=datetime.datetime(1899,12,30)+datetime.timedelta(days=struct.unpack('<d',x)[0])
                    elif t in (10,12):v=text(x)
                    elif t in (9,11):v=x
                    elif t in (6,7):v=struct.unpack('<f' if t==6 else '<d',x)[0]
                    else:raise ValueError((k,t))
                out[k]=v
            yield out
def catalog(p):
    return {d['Id']:d['Name'] for d in rows(p,2,['Id','Name','Type']) if d['Type']==1 and d['Id']>=16}
