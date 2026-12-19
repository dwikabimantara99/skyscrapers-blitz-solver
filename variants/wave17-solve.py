# Skyscrapers Blitz: descending-height rook layers, MRV scan with
# lazy row masks from 81-byte visibility tables (LOG[0]=8: no taller
# in front); packed line state, snapshot per frame, restart portfolio.
# Zip portfolio q/rev-mask/budget; h=2 state writes are never read.
from posix import environ,listdir,open,read,write,_exit
LT=b'\xfe\0\0\0\0\0\0\0\0\0\xfd\xf9\xf1\xe1\xc1\x81\1\1\0\0\xfa\xf6\xee\xde\xbe~\xfe\0\0\0\xf4\xec\xdc\xbc|\xfc\0\0\0\0\xe8\xd8\xb8x\xf8\0\0\0\0\0\xd0\xb0p\xf0\0\0\0\0\0\0\xa0`\xe0\0\0\0\0\0\0\0@\xc0\0\0\0\0\0\0\0\0\x80'
LOG=b'\b\0\1\0\2\0\0\0\3\0\0\0\0\0\0\0\4\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\5\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\6\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\7'
RLT=b'\x7f\0\0\0\0\0\0\0\0\0\xbf\x9f\x8f\x87\x83\x81\x80\x80\0\0_ow{}~\x7f\0\0\0/7;=>?\0\0\0\0\x17\x1b\x1d\x1e\x1f\0\0\0\0\0\v\r\x0e\x0f\0\0\0\0\0\0\5\6\7\0\0\0\0\0\0\0\2\3\0\0\0\0\0\0\0\0\1'
ALLOW={}
def solve(n,cl):
 full=(1<<n)-1
 def aget(kk,st):
  if (m:=ALLOW.get(k:=kk|st)) is not None:return m
  m=full^(occ:=st&255)
  if (x:=kk>>20&15):m&=LT[(x-(st>>8&15))*9+LOG[occ&-occ]]
  if (y:=kk>>16&15):m&=RLT[(y-(st>>12))*9+n-occ.bit_length()]>>(8-n)
  ALLOW[k]=m;return m
 ri0,ci0=[[(a-48)<<20|(b-48)<<16|n<<24 for a,b in zip(x,y)] for x,y in ((cl[3*n:],cl[n:2*n]),(cl[:n],cl[2*n:3*n]))]
 for q,rev,u in zip(b"\0\1\0\1\0",b"\0\xff\xff\0\xff",(550,3200,200,4000,999999999)):
  ri,ci=(ci0,ri0) if q else (ri0,ci0)
  g=[0]*(n+1);t=0;cs=(rs:=[0]*n)[:]
  def rec(h,L,M,C,E,Bc,cs0,LOG=LOG):
   nonlocal t;rs0=rs.copy();cs0s=cs.copy()
   while True:
    if not M:
     g[h]=L
     if h==2:g[1]=((1<<(n*n))-1)^sum(g);return True
     h-=1;L=0;M=C=full;Bc=(E:=[None]*n)[:];cs0=cs[:];continue
    z=9;m=M
    while m:
     r=LOG[(b:=m&-m)];m^=b
     if (d:=E[r]) is None:
      mm=d=aget(ri[r],rs[r])
      while mm:
       cc=LOG[(bb:=mm&-mm)];mm^=bb
       if (bc:=Bc[cc]) is None:
        Bc[cc]=bc=aget(ci[cc],cs0[cc])
       if not bc&b:d^=bb
      E[r]=d
     d&=C
     if (cnt:=d.bit_count())<z or n==8 and cnt==z and d^rev<B^rev:
      B=d;z=cnt;rb=b
      if cnt<2:break
    t+=1
    if t>u:res=None;break
    if not z:res=False;break
    if z>1:
     d=B;r=LOG[rb]
     while d:
      d^=(b:=1<<(d.bit_length()-1) if rev else d&-d);c=LOG[b]
      rs[r]=(ors:=rs[r])+b+(((o:=ors&255)&b-1==0)*256+(o<b)*4096)
      cs[c]=(ocs:=cs[c])+rb+(((o:=ocs&255)&rb-1==0)*256+(o<rb)*4096)
      res=rec(h,L|b<<r*n,M^rb,C^b,E,Bc,cs0)
      rs[r]=ors;cs[c]=ocs
      if res is not False:break
     break
    c=LOG[b:=B];r=LOG[rb]
    rs[r]=(ors:=rs[r])+b+(((o:=ors&255)&b-1==0)*256+(o<b)*4096)
    cs[c]=(ocs:=cs[c])+rb+(((o:=ocs&255)&rb-1==0)*256+(o<rb)*4096)
    L|=b<<r*n;M^=rb;C^=b
   if res is True:return True
   rs[:]=rs0;cs[:]=cs0s;return res
  res=rec(n,0,full,full,[None]*n,[None]*n,cs[:])
  if res is None:continue
  if not res:return
  out=bytearray(b"\n"*n*(n+1))
  for h,B in enumerate(g):
   e=48+h
   while B:
    i=(B&-B).bit_length()-1;B^=1<<i
    out[(i%n)*(n+1)+i//n if q else i+i//n]=e
  return out
def run(data):
 d=data[::2];out=b"";i=0
 while i<len(d):
  if not (v:=solve(n:=d[i]-48,d[i+1:(i:=i+1+4*n)])):raise ValueError
  out+=v
 return out
if __name__=="__main__":
 v=run(read(open((idir:=environ.get(b"MAKEFUN_INPUT_DIR",b"/input"))+b"/"+(name:=listdir(idir)[0]),0),65536))
 fd=open((environ.get(b"MAKEFUN_OUTPUT_DIR",b"/output"))+b"/"+name[:-3]+b".out",577,420)
 while v:v=v[write(fd,v):]
 _exit(0)
