# Makes the HD textures of OpenLara for PS Vita from the sheets that the game writes in HD/dump
#   python hd_textures.py <folder of realesrgan-ncnn-vulkan> <folder with the .raw files> <folder for the .hd files>
# It needs Python 3 with numpy and opencv-python, and Real-ESRGAN (the portable version): https://github.com/xinntao/Real-ESRGAN/releases
import sys,os,subprocess,struct,tempfile,numpy as np,cv2
def ai(rgb,tool):
    with tempfile.TemporaryDirectory() as d:
        i,o=os.path.join(d,'in.png'),os.path.join(d,'out.png'); cv2.imwrite(i,rgb[...,::-1])
        subprocess.run([os.path.join(tool,'realesrgan-ncnn-vulkan'),'-i',i,'-o',o,'-n','realesrgan-x4plus','-s','4','-t','192','-m',os.path.join(tool,'models')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return cv2.imread(o)[...,::-1]
P=16 # context around each picture
def wraps(t,ax): # does the picture continue on its opposite side?
    t=t.astype(np.float32); t=t if ax==0 else t.transpose(1,0,2)
    if len(t)<8: return False
    return np.abs(t[0]-t[-1]).mean() < 1.3*np.abs(np.diff(t,axis=0)).mean()+1
def solid(t): # what is transparent takes the colour of the nearest solid pixel, or the model would draw dark outlines
    al=t[...,3]>127
    if al.all() or not al.any(): return t[...,:3],al
    _,l=cv2.distanceTransformWithLabels((~al).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    near=np.zeros((l.max()+1,3),np.uint8); near[l[al]]=t[...,:3][al]; return near[l],al
def down(x,s): return cv2.resize(x,(x.shape[1]//s,x.shape[0]//s),interpolation=cv2.INTER_AREA)
def tame(C,up,s): # the model draws the lines; colours and grain stay the ones of the original
    G=lambda x,r: cv2.GaussianBlur(x,(0,0),r); big=lambda x: cv2.resize(x,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
    C=C.astype(np.float32); up=up.astype(np.float32); cub=big(C)
    g=C@np.array([.3,.6,.1],np.float32); x=cv2.Sobel(g,cv2.CV_32F,1,0); y=cv2.Sobel(g,cv2.CV_32F,0,1)
    xx,yy,xy=G(x*x,2),G(y*y,2),G(x*y,2); co=np.sqrt((xx-yy)**2+4*xy*xy)/(xx+yy+60) # 1 = a clean line, 0 = grain
    w=np.clip(big(G(np.clip((co-.12)/.35,0,1),1)),0,1)[...,None]*.7+.3
    d=C-down(up,s); l=G(d,2.5); up=up+big(l)+.4*big(d-l) # all of the soft part of what was lost, half of the fine one
    up=cub+(up-cub)*w
    k=np.ones((3,3),np.uint8); lo=big(cv2.erode(C,k)); hi=big(cv2.dilate(C,k)); m=.12*(hi-lo)
    return np.clip(np.clip(up,lo-m,hi+m),0,255)
def enlarge(a,tiles,tool,s):
    h,w=a.shape[:2]; R=[]; X=Y=H=0; W=2048
    T=sorted((t for t in tiles.tolist() if t[2]>0 and t[3]>0),key=lambda t:(-t[3],-t[2]))
    for x,y,tw,th in T: # every picture on its own, with what it has around it in the game (itself again, or its mirror)
        if X+tw+2*P>W: X=0; Y+=H; H=0
        R.append((x,y,tw,th,X,Y)); X+=tw+2*P; H=max(H,th+2*P)
    C=np.zeros((Y+H,W,3),np.uint8); info=[]
    for x,y,tw,th,X,Y in R:
        c,al=solid(a[y:y+th,x:x+tw]); m=[]
        for ax,n in((0,th),(1,tw)):
            i=np.arange(-P,n+P); m.append(i%n if al.all() and wraps(c,ax) else np.abs((i+n)%(2*n)-n+.5).astype(int).clip(0,n-1) if n>1 else i*0)
        C[Y:Y+th+2*P,X:X+tw+2*P]=c[m[0]][:,m[1]]; info.append(al)
    up=np.zeros((C.shape[0]*4,W*4,3),np.uint8)
    for y in range(0,C.shape[0],1024): up[y*4:(y+1024)*4]=ai(C[y:y+1024],tool)
    if s!=4: up=down(up,4//s)
    up=tame(C,up,s)
    out=np.zeros((h*s,w*s,4),np.float32); B=4*s
    for (x,y,tw,th,X,Y),al in zip(R,info):
        t=up[Y*s:(Y+th+2*P)*s,X*s:(X+tw+2*P)*s][P*s:-P*s,P*s:-P*s]
        if al.all(): A=np.ones(t.shape[:2],np.float32)
        else:
            A=cv2.resize(np.pad(al,2,mode='edge').astype(np.float32),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
            A=np.clip((cv2.GaussianBlur(A,(0,0),s*.6)-.5)*2.5+.5,0,1)[2*s:-2*s,2*s:-2*s]
        t=np.dstack([t*A[...,None],A*255])
        x0,y0,x1,y1=max(x*s-B,0),max(y*s-B,0),min((x+tw)*s+B,w*s),min((y+th)*s+B,h*s)
        iy=(np.arange(y0,y1)-y*s).clip(0,th*s-1); ix=(np.arange(x0,x1)-x*s).clip(0,tw*s-1)
        e=t[iy][:,ix]
        if a[max(y-1,0),x,3]==0 and a[y,x,3]: # sprites have an empty border
            f=np.zeros(e.shape[:2],bool); f[y*s-y0:y*s-y0+th*s,x*s-x0:x*s-x0+tw*s]=True; e=e*f[...,None]
        out[y0:y1,x0:x1]=e
    return out.round().astype(np.uint8)
def blocks(a): h,w=a.shape[:2]; return a.reshape(h//4,4,w//4,4,4).transpose(0,2,1,3,4).reshape(-1,16,4).astype(np.float32)
def bc3(a):
    out=[]; B=blocks(a)
    for k in range(0,len(B),65536):
        b=B[k:k+65536]; n=len(b); c=b[...,:3]; m=c.mean(1,keepdims=True); d=c-m
        cov=np.einsum('nki,nkj->nij',d,d); v=np.ones((n,3),np.float32)
        for _ in range(6): v=np.einsum('nij,nj->ni',cov,v); v/=np.linalg.norm(v,axis=1,keepdims=True)+1e-6
        t=np.einsum('nki,ni->nk',d,v); lo,hi=t.min(1),t.max(1)
        e0=m[:,0]+v*hi[:,None]; e1=m[:,0]+v*lo[:,None]
        S=np.array([31,63,31],np.float32)
        for it in range(3):
            q0=np.clip(np.round(e0*S/255),0,S).astype(np.int32); q1=np.clip(np.round(e1*S/255),0,S).astype(np.int32)
            p0=(q0[:,0]<<11)|(q0[:,1]<<5)|q0[:,2]; p1=(q1[:,0]<<11)|(q1[:,1]<<5)|q1[:,2]
            x=p0<p1; p0,p1=np.where(x,p1,p0),np.where(x,p0,p1); q0,q1=np.where(x[:,None],q1,q0),np.where(x[:,None],q0,q1)
            f0=q0*255/S; f1=q1*255/S; W=np.array([1,0,2/3,1/3],np.float32)
            pal=f0[:,None]*W[None,:,None]+f1[:,None]*(1-W)[None,:,None]
            ix=((c[:,:,None]-pal[:,None])**2).sum(-1).argmin(2)
            if it==2: break
            w=W[ix]; aa=(w*w).sum(1); bb=((1-w)**2).sum(1); ab=(w*(1-w)).sum(1); D=aa*bb-ab*ab; ok=D>1e-3; D=np.where(ok,D,1)[:,None]
            ca=(w[...,None]*c).sum(1); cb=((1-w)[...,None]*c).sum(1)
            e0=np.where(ok[:,None],(ca*bb[:,None]-cb*ab[:,None])/D,f0); e1=np.where(ok[:,None],(cb*aa[:,None]-ca*ab[:,None])/D,f1)
        ix=np.where((p0==p1)[:,None],0,ix).astype(np.uint32); ci=(ix<<(2*np.arange(16,dtype=np.uint32))).sum(1).astype(np.uint32)
        al=b[...,3]; a0=al.max(1).round().astype(np.int64); a1=al.min(1).round().astype(np.int64)
        Wa=np.array([1,0]+[(7-i)/7 for i in range(1,7)]); pa=a0[:,None]*Wa+a1[:,None]*(1-Wa)
        ia=np.abs(al[:,:,None]-pa[:,None]).argmin(2); ia=np.where((a0==a1)[:,None],0,ia).astype(np.uint64)
        bits=(ia<<(3*np.arange(16,dtype=np.uint64))).sum(1).astype(np.uint64)
        o=np.zeros(n,dtype=[('a','<u8'),('p0','<u2'),('p1','<u2'),('i','<u4')])
        o['a']=a0.astype(np.uint64)|(a1.astype(np.uint64)<<np.uint64(8))|(bits<<np.uint64(16)); o['p0'],o['p1'],o['i']=p0,p1,ci; out.append(o)
    return np.concatenate(out)
def spread(v):
    r=np.zeros_like(v)
    for i in range(12): r|=((v>>i)&1)<<(2*i)
    return r
def swizzle(b,w,h): # blocks, same order as swizzleTiles
    t=min(w,h); y,x=np.mgrid[0:h,0:w]; p=(y//t*(w//t)+x//t)*t*t+(spread(x%t)<<1|spread(y%t)); o=np.empty_like(b); o[p.ravel()]=b; return o
def pack(a,path):
    h,w=a.shape[:2]; L=[]; m=a.astype(np.float32)
    while min(m.shape[:2])>=32 and len(L)<6:
        y,x=m.shape[:2]; L.append(swizzle(bc3(m),x//4,y//4).tobytes()); m=m.reshape(y//2,2,x//2,2,4).mean((1,3))
    open(path,'wb').write(b'OLHD'+struct.pack('<3I',w,h,len(L))+b''.join(L)); return len(L)
def read(f):
    k,w,h=os.path.basename(f)[:-4].split('_'); w,h=int(w),int(h); d=open(f,'rb').read()
    return k,np.frombuffer(d[:w*h*4],np.uint8).reshape(h,w,4),np.frombuffer(d[w*h*4:],np.int16).reshape(-1,4)
if __name__=='__main__':
    if len(sys.argv)!=4: sys.exit(open(__file__,encoding='utf8').read().split('import ')[0])
    tool,src,dst=sys.argv[1:]; os.makedirs(dst,exist_ok=True)
    for f in sorted(x for x in os.listdir(src) if x.endswith('.raw')):
        k,a,tiles=read(os.path.join(src,f)); h,w=a.shape[:2]; out=os.path.join(dst,k+'.hd')
        if min(w,h)<32 or os.path.exists(out): continue
        s=4
        while max(w,h)*s>4096: s//=2 # (the largest texture of the Vita)
        if s<2: continue
        pack(enlarge(a,tiles,tool,s),out); print(k,'%dx%d'%(w*s,h*s),flush=True)
