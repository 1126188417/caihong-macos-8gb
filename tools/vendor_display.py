"""Caihong round 7. Only verified local backup files, no raw device or network.
Static vendor DTBs and candidate overlays cannot prove boot-time selection.
Run with Python 3.11+ as a regular user. Do not share the input ZIP.
"""
from pathlib import Path
import hashlib, json, os, re, struct, subprocess, sys, tempfile, zipfile
IDS=(2,6,10,14)
M=1<<20
def check(ok,msg):
    if not ok:raise ValueError(msg)
def words(x):
    return [v for v, in struct.iter_unpack('>I',x)]
def tree(b):
    magic,n,p,s,_,_,_,_,ns,np=struct.unpack_from('>10I',b)
    check(magic==0xd00dfeed and n==len(b) and p+np<=n and s+ns<=n,'FDT bounds')
    end=p+np
    nodes={}
    stack=[]
    while p+4<=end:
        t=struct.unpack_from('>I',b,p)[0];p+=4
        if t==1:
            q=b.index(0,p,end)
            stack.append(b[p:q].decode('ascii'));p=(q+4)&~3
            key='/'.join(stack)
            check(key not in nodes,'duplicate node')
            nodes[key]={}
        elif t==2:stack.pop()
        elif t==3:
            l,i=struct.unpack_from('>II',b,p);p+=8
            check(i<ns and p+l<=end,'FDT property bounds')
            key=b[s+i:b.index(0,s+i,s+ns)].decode('ascii')
            nodes['/'.join(stack)][key]=b[p:p+l]
            p=(p+l+3)&~3
        elif t==4:continue
        elif t==9:
            check(not stack and '' in nodes,'FDT root')
            return nodes
        else: raise ValueError('FDT token')
    raise ValueError("FDT missing end")
TOOL='/usr/bin/fdtoverlay'
VENDOR_PIN='c31ab6587da877ca8e941120e1b808dbb6930950115a1a4179856c29a8d73b41'
def integer(v):return int.from_bytes(v,'big')
def parent(p):return p.rsplit('/',1)[0]
def enabled(nodes,p):
    while p:
        if nodes.get(p,{}).get('status',b'okay').rstrip(b'\0') not in (b'okay',b'ok'):return False
        p=parent(p)
    return True
def cells(d):
    return integer(d.get('#address-cells',b'\2')),integer(d.get('#size-cells',b'\1'))
def translated(nodes,bus,a,n):
    # Restricted to simple linear address ranges. Missing mappings are unknown.
    while bus:
        d=nodes.get(bus,{})
        val=d.get('ranges')
        if val is None:return None
        if val:
            ac,sc=cells(d)
            up=cells(nodes.get(parent(bus),{}))[0]
            if not all(c in (1,2) for c in (ac,sc,up)):return None
            sz=(ac+up+sc)*4
            if len(val)%sz:return None
            found=[]
            for j in range(0,len(val),sz):
                x=j+ac*4;y=x+up*4
                lo,host,span=map(integer,(val[j:x],val[x:y],val[y:j+sz]))
                if lo<=a and a+n<=lo+span:found.append(host+a-lo)
            if len(found)!=1:return None
            a=found[0]
        bus=parent(bus)
    return a
def regs(nodes,p):
    bus=parent(p);a,s=cells(nodes.get(bus,{}))
    b=nodes[p].get('reg',b'')
    if a not in (1,2) or s not in (1,2) or len(b)%(4*(a+s)):return
    for j in range(0,len(b),4*(a+s)):
        addr=integer(b[j:j+a*4]);n=integer(b[j+a*4:j+4*(a+s)])
        if n:yield addr,n,translated(nodes,bus,addr,n)

def report(nodes):
    handles = {integer(d["phandle"]): p for p,d in nodes.items() if len(d.get("phandle",b""))==4}
    targets = set()
    kinds = {}
    for p,d in nodes.items():
        name=p.rsplit("/",1)[-1].lower()
        compat=d.get("compatible",b"").split(b"\0")
        if b"simple-framebuffer" in compat:
            kinds[p]="simplefb"
        elif "splash" in name or "framebuffer" in name or name.startswith("cont_splash"):
            kinds[p]="splash" if "splash" in name else "framebuffer"
        elif p.startswith("/reserved-memory/") and any(
                a is not None and a<=0xd5100000<a+n for _,n,a in regs(nodes,p)):
            kinds[p]="covers_gop"
        if p in kinds or re.search(r'mdss|display|dpu|dsi',name):
            for h in words(d.get("memory-region",b"")):
                if h in handles: targets.add(handles[h])
    for p in sorted(targets):
        kinds.setdefault(p,"display_memory")
    rows=[]
    for p,kind in kinds.items():
        d=nodes[p]
        row=dict(kind=kind,enabled=enabled(nodes,p),referenced=p in targets,
                 cells=cells(nodes.get(parent(p),{})),
                 ranges=[[hex(a) if a is not None else None,n] for _,n,a in regs(nodes,p)])
        for k in ("width","height","stride"):
            if len(d.get(k,b""))==4:row[k]=integer(d[k])
        fmt=d.get("format",b"").rstrip(b"\0")
        if fmt:row["format"]=fmt.decode() if fmt in (b"x8r8g8b8",b"a8r8g8b8",b"r5g6b5",b"x8b8g8r8",b"a8b8g8r8",b"r8g8b8") else "other"
        rows.append(row)
    return dict(root_cells=cells(nodes[""]),display=rows)

def apply_overlay(base,ov):
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder)
        (p/'base.dtb').write_bytes(base)
        (p/'candidate.dtbo').write_bytes(ov)
        proc=subprocess.run([TOOL,'-i','base.dtb','-o','merged.dtb','candidate.dtbo'],cwd=p,
                            capture_output=True,timeout=20)
        check(proc.returncode==0,'overlay rejected')
        return report(tree((p/'merged.dtb').read_bytes()))
def vendor(base,dtbo):
    nodes=tree(base)
    check(words(nodes['']['qcom,msm-id'])==[577,131072],'base selector')
    r=report(nodes)
    magic,total,h,step,count,at,_,version=struct.unpack_from('>8I',dtbo)
    check(magic==0xd7b7ab1e and total<=len(dtbo) and count==16 and step>=32 and at+count*step<=total and version==0,'DTBO bounds')
    groups=[];bad=[]
    if not os.access(TOOL,os.X_OK):return dict(base4=r,overlays='fdtoverlay unavailable',actual_selection_known=False)
    for i in IDS:
        n,p=struct.unpack_from('>II',dtbo,at+i*step)
        check(40<=n<=total-p,'candidate size')
        blob=dtbo[p:p+n]
        vals=words(tree(blob)['']['qcom,msm-id'])
        check((577,131072) in zip(vals[::2],vals[1::2]),'overlay selector')
        try:result=apply_overlay(base,blob)
        except (ValueError,OSError,struct.error,subprocess.SubprocessError):bad.append(i);continue
        for g in groups:
            if g['summary']==result:g['ids'].append(i);break
        else:groups.append(dict(ids=[i],summary=result))
    for g in groups:
        if g['summary']==r:g['summary']='same_as_base4'
    return dict(base4=r,overlays=groups,failed=bad,actual_selection_known=False)
def backup(path,pin):
    with path.open('rb') as f:
        check(hashlib.file_digest(f,'sha256').hexdigest()==pin,'ZIP 校验失败')
        f.seek(0)
        with zipfile.ZipFile(f) as z:
            with z.open('vendor_boot_a.img') as stream:
                h=stream.read(4096)
                check(h[:8]==b'VNDRBOOT' and struct.unpack_from('<II',h,8)==(4,4096),'vendor header')
                start=4096+((struct.unpack_from('<I',h,24)[0]+4095)//4096)*4096
                length=struct.unpack_from('<I',h,2100)[0]
                check(40<=length<=64*M and start+length<=192*M,'vendor size')
                stream.seek(start);v=stream.read(length)
            check(hashlib.sha256(v).hexdigest()==VENDOR_PIN,'vendor DTB hash')
            offset=0;bases=[]
            while offset<len(v):
                m,n=struct.unpack_from('>II',v,offset)
                check(m==0xd00dfeed and 40<=n<=len(v)-offset,'base bounds')
                bases.append(v[offset:offset+n]);offset+=n
            check(len(bases)==6,'base count')
            check(z.getinfo('dtbo_a.img').file_size==24*M,'dtbo size')
            return vendor(bases[4],z.read('dtbo_a.img'))

if __name__=="__main__":
    if os.geteuid()==0 or len(sys.argv)!=3:
        sys.exit("Run without sudo: python3 -I -B vendor_display.py backup.zip expected_sha256")
    try:
        path=Path(sys.argv[1])
        check(path.is_file() and re.fullmatch("[0-9a-f]{64}",sys.argv[2]),"input")
        result=backup(path,sys.argv[2])
    except (OSError,ValueError,RuntimeError,KeyError,struct.error,IndexError,zipfile.BadZipFile):
        sys.exit("STOP: check backup path, hash and format. No need to share the ZIP.")
    print("R7 vendor candidates only",json.dumps(result,separators=(",",":")))
