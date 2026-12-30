"""Deterministic inputs and independent reference outputs for each matched case."""
import itertools
import json
import math
import random
import struct
from array import array
from bisect import bisect_left
from functools import lru_cache
from collections import Counter

MASK = (1 << 64)-1
SEED = 829347
K = 1024
M = K*K


def words(n):
    a = array("Q")
    a.frombytes(random.Random(SEED+n).randbytes(n*8))
    return a


def bits(x):
    return struct.unpack("Q",struct.pack("d",x))[0]


def floats(n, seed):
    return array("d", (v/64 for v in random.Random(seed).randbytes(n)))


@lru_cache(None)
def chain(n, seed=SEED):
    # Frozen results for the two long cases from the separately validated parent suite.
    if seed == SEED and n in (100_000_000,1_000_000_000):
        return {100_000_000:12490924821724813452,1_000_000_000:5467567938075088573}[n]
    x = seed
    for i in range(n):
        x = ((x ^ (x>>17))*1664525+i) & MASK
    return x


def case(category, family, size, fn, work, unit, a=b"", b=b"", out=b"", result=0,
         op=0, n=0, jobs=0, limit=30):
    return dict(category=category,family=family,size=str(size),fn=fn,work=work,unit=unit,
                a=bytes(a),b=bytes(b),out=bytes(out),expected=result,op=op,n=n,jobs=jobs,limit=limit)


def cpu():
    for n in (100_000,500_000,2_000_000):
        yield case("CPU","ALU chain",n,"mix",n,"updates",n=n,result=chain(n))
        s=0
        for j in range(4):
            s ^= chain(n,SEED+j)
        yield case("CPU","Four lanes",n,"lanes",n*4,"updates",n=n,result=s)
        x=SEED
        f=0.75
        for i in range(n):
            x=((x*1664525+i)&MASK)//((i&255)+3)
            f=0.0000000001+0.999999999*f
        yield case("CPU","Integer division",n,"divide",n,"updates",n=n,result=x)
        yield case("CPU","FP64 chain",n,"real",n,"updates",n=n,result=bits(f))
    for n in (65536,524288):
        a=words(n)
        for p in (58,63,64):
            t=(1<<p) if p<64 else MASK
            s=0
            for x in a:
                s=(s+x)&MASK if x<t else s^x
            yield case("CPU","Conditional "+{58:"1.56%",63:"50%",64:"~100%"}[p],n,"select",n,"items",a,result=s,op=t)


def memory():
    for kib in (16,128,512,2048,8192,32768):
        a=words(kib*128)
        passes=32768//kib
        yield case("Memory","Sequential sum",f"{kib} KiB","sum",len(a)*8*passes,"bytes",
                   a,n=passes,result=sum(a)*passes&MASK)
        n=len(a)
        mask=n-1
        a=array("Q",((1664525*i+1013904223)&mask for i in range(n)))
        x=0
        steps=300007 if kib<=2048 else 100003
        for _ in range(steps):
            x=(1664525*x+1013904223)&mask
        yield case("Memory","Dependent loads",f"{kib} KiB","chase",steps,"loads",a,n=steps,result=x)


def structures():
    families=["Histogram","Prefix scan","Indirect gather","Binary search","Stack","Ring buffer",
              "Linear probing","Bitset","Counting sort","Euclidean GCD","Growing vector"]
    cats=["Algorithms","Algorithms","Memory","Algorithms","Containers","Containers","Containers",
          "Containers","Algorithms","Math","Containers"]
    for n in (8192,65536,262144):
        data=words(n)
        for op,(cat,family) in enumerate(zip(cats,families)):
            a=data
            dst=array("Q")
            s=0
            if op==0:
                hist=Counter(x&255 for x in a)
                dst=array("Q",(hist[i] for i in range(256)))
            elif op==1:
                dst=array("Q",(v&MASK for v in itertools.accumulate(a)))
                s=dst[-1]
            elif op==2:
                dst=array("Q",(a[x&(n-1)] for x in a))
            elif op==3:
                a=array("Q",sorted(x%(4*n) for x in a))
                s=sum(bisect_left(a,i*1664525%(4*n)) for i in range(n))
            elif op==4:
                dst=array("Q",[0])*n
                stack=[]
                for v in a:
                    if stack and not v%2:
                        s ^= stack.pop()
                    else:
                        dst[len(stack)]=v
                        stack.append(v)
            elif op==5:
                dst=a[-1024:]
                for v in a[:-1024]:
                    s ^= v
            elif op==6:
                dst=array("Q",[0])*(2*n)
                a=array("Q",(1+x%(4*n) for x in a))
                s=len(set(a))
                for x in a:
                    j=(x*2654435761)%(2*n)
                    while dst[j] not in (0,x):
                        j=(j+1)%(2*n)
                    dst[j]=x
            elif op==7:
                dst=array("Q",[0])*(n//64)
                distinct=set(x%n for x in a)
                s=len(distinct)
                for x in distinct:
                    dst[x//64]|=1<<(x%64)
            elif op==8:
                vals=[x&255 for x in a]
                hist=Counter(vals)
                dst=array("Q",sorted(vals))
                dst.extend(hist[i] for i in range(256))
            elif op==9:
                s=sum(math.gcd(x>>32,x&0xffffffff) for x in a)
            elif op==10:
                dst=a[::-1]
            yield case(cat,family,n,"ints",n,"items",a,out=dst,op=op,result=s)
        for order,arr in (("random",data),("ascending",array("Q",sorted(data))),
                          ("duplicates",array("Q",(x&15 for x in data)))):
            yield case("Algorithms","Heapsort "+order,n,"sort",n,"items",arr,out=array("Q",sorted(arr)))
    for n in (100000,500000,2000000):
        flags=bytearray(n)
        for p in range(2,math.isqrt(n-1)+1):
            if not flags[p]:
                flags[p*p::p]=b"\1"*len(flags[p*p::p])
        yield case("Algorithms","Prime sieve",n,"sieve",n,"items",out=flags,result=n-2-sum(flags))


def text():
    for n in (32768,262144,1048576):
        rng=random.Random(SEED+n)
        phrase=b"GET /target get file 200 OK\nExample TEXT 42\t data "
        base=(phrase*(n//len(phrase)+1))[:n]
        names=["ASCII uppercase","Word boundaries","Find get","CSV numeric sum","Log 5xx count",
               "Run-length encoding","Image threshold","UTF-8 codepoints","JSON minify"]
        for op,fam in enumerate(names):
            s=0
            dst=b""
            a=base
            if op==0:
                dst=a.upper()
            elif op==1:
                s=len(a.split())
            elif op==2:
                s=a.count(b"get")
            elif op==3:
                a=b"124,521,99,7,12\n"*(n//16)
                s=sum(map(int,a.replace(b"\n",b",").split(b",")[:-1]))
            elif op==4:
                a=b"200 ok\n500 fail\n302 redirect\n503 busy\n"*(n//38)
                s=sum(line.startswith(b"5") for line in a.splitlines())
            elif op==5:
                a=(b"A"*14+b"B"*8+b"aabbcc"+b"Z"*260)*(n//288)
                dst=bytearray()
                for x,group in itertools.groupby(a):
                    size=len(list(group))
                    while size:
                        run=min(255,size)
                        dst.extend((run,x))
                        size-=run
                s=len(dst)
                dst.extend(bytes(2*len(a)-s))
            elif op==6:
                a=rng.randbytes(n)
                dst=a.translate(bytes([0]*128+[255]*128))
            elif op==7:
                a=("hello café دنیا 世界 🌍\n".encode())*(n//32)
                s=len(a.decode())
            else:
                record={"name":'sample "A"',"id":41,"ready":True}
                docs=[record]*(n//52)
                a=json.dumps(docs,indent=1).encode()
                dst=json.dumps(docs,separators=(",",":")).encode()
                s=len(dst)
                dst+=bytes(len(a)-s)
            yield case("Strings" if op in (0,1,2,7) else "Applications",fam,
                       f"{len(a)} B","bytes",len(a),"bytes",a,out=dst,result=s,op=op)

def numeric():
    for n in (16384,131072,1048576):
        a,b=floats(n,31),floats(n,49)
        for op,name in enumerate(["Dot product","Cubic polynomial","3-point stencil",
                                  "Scalar add","Scalar multiply","Vector add","Vector multiply","Vector triad","Scalar triad"]):
            s=0
            if op==0:
                c=array("d",[0])*n
                s=bits(sum(x*y for x,y in zip(a,b)))
            elif op==1:
                c=array("d",(x**3+2*x+y for x,y in zip(a,b)))
            elif op==2:
                c=array("d",[0])
                c.extend((x+2*y+z)/4 for x,y,z in zip(a,a[1:],a[2:]))
                c.append(0)
            elif op in (3,5):
                c=array("d",(x+y for x,y in zip(a,b)))
            elif op in (4,6):
                c=array("d",(x*y for x,y in zip(a,b)))
            else:
                c=array("d",(x+3*y for x,y in zip(a,b)))
            cat="Math" if op<3 else "SIMD" if 5<=op<=7 else "Optimization"
            yield case(cat,name,n,"triad" if op==8 else "fp",n,"elements",a,b,c,s,op)
    for n in (64,128,192):
        a,b=floats(n*n,31),floats(n*n,49)
        rows=[a[i:i+n] for i in range(0,n*n,n)]
        cols=[b[i::n] for i in range(n)]
        ref=array("d",(sum(x*y for x,y in zip(row,col)) for row in rows for col in cols))
        for fn,order in (("naive","IJK"),("matrix","IKJ"),("tiled","Tile32")):
            yield case("Matrix",order,n,fn,2*n**3,"FLOP",a,b,ref,n=n)


def systems():
    for size in (256*K,4*M):
        a=random.Random(SEED).randbytes(size)
        for chunk in (1024,16384,65536):
            for op,name in enumerate(["Cached read","Buffered write"]):
                yield case("File I/O",name,f"{size//K} KiB / {chunk//K} KiB chunks","file",
                           size,"bytes",a,out=a,result=len(a),n=chunk,op=op)
    for fn,name in (("tcp","TCP loopback"),("unixsock","Unix stream")):
        for chunk in (64,1024,16384):
            for count in (1,128):
                a=random.Random(SEED).randbytes(chunk*count)
                yield case("Networking",name,f"{chunk} B × {count}",fn,count,"roundtrips",a,out=a,result=len(a),n=chunk,op=2)
    for lanes in (1,4,16,32):
        for packets in (256,2048):
            a=random.Random(SEED).randbytes(256*packets)
            yield case("Async","Nonblocking datagrams",f"{lanes} lanes / {packets} packets",
                       "pump",packets,"packets",a,out=a,result=len(a),n=lanes)
    for width in (1,2,4,8):
        for jobs,cat,name in ((8,"Scalability","Fixed work"),(width,"Concurrency","Fixed work per thread")):
            n=300000 if cat=="Scalability" else 400000
            ref=array("Q",(chain(n,SEED+i) for i in range(jobs)))
            yield case(cat,name,f"{width} workers","parallel",jobs*n,"updates",out=ref,op=width,n=n,jobs=jobs)


def stress():
    for n,limit in ((100_000_000,30),(1_000_000_000,30)):
        yield case("Stress","Long ALU chain",n,"mix",n,"updates",n=n,result=chain(n),limit=limit)
    a=random.Random(SEED).randbytes(64*M)
    yield case("Stress","Large image threshold","64 MiB","bytes",len(a),"bytes",a,
               out=a.translate(bytes([0]*128+[255]*128)),op=6,limit=30)


GROUPS=[cpu,memory,structures,text,numeric,systems,stress]
