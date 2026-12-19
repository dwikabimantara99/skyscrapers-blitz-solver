# Skyscrapers Blitz: descending-height rook layers, iterative stack
# (2 code objects), packed clue state in rs/cs, PCNT popcount table,
# lazy row masks, restart portfolio q/rev/budget identical to wave15.
from posix import environ,listdir,open,read,write,_exit
LT=b'\xfe\0\0\0\0\0\0\0\0\0\xfd\xf9\xf1\xe1\xc1\x81\1\1\0\0\xfa\xf6\xee\xde\xbe~\xfe\0\0\0\xf4\xec\xdc\xbc|\xfc\0\0\0\0\xe8\xd8\xb8x\xf8\0\0\0\0\0\xd0\xb0p\xf0\0\0\0\0\0\0\xa0`\xe0\0\0\0\0\0\0\0@\xc0\0\0\0\0\0\0\0\0\x80'
LOG=b'\b\0\1\0\2\0\0\0\3\0\0\0\0\0\0\0\4\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\5\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\6\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\7'
RLT=b'\x7f\0\0\0\0\0\0\0\0\0\xbf\x9f\x8f\x87\x83\x81\x80\x80\0\0_ow{}~\x7f\0\0\0/7;=>?\0\0\0\0\x17\x1b\x1d\x1e\x1f\0\0\0\0\0\v\r\x0e\x0f\0\0\0\0\0\0\5\6\7\0\0\0\0\0\0\0\2\3\0\0\0\0\0\0\0\0\1'
PCNT=b'\x00\x01\x01\x02\x01\x02\x02\x03\x01\x02\x02\x03\x02\x03\x03\x04\x01\x02\x02\x03\x02\x03\x03\x04\x02\x03\x03\x04\x03\x04\x04\x05\x01\x02\x02\x03\x02\x03\x03\x04\x02\x03\x03\x04\x03\x04\x04\x05\x02\x03\x03\x04\x03\x04\x04\x05\x03\x04\x04\x05\x04\x05\x05\x06\x01\x02\x02\x03\x02\x03\x03\x04\x02\x03\x03\x04\x03\x04\x04\x05\x02\x03\x03\x04\x03\x04\x04\x05\x03\x04\x04\x05\x04\x05\x05\x06\x02\x03\x03\x04\x03\x04\x04\x05\x03\x04\x04\x05\x04\x05\x05\x06\x03\x04\x04\x05\x04\x05\x05\x06\x04\x05\x05\x06\x05\x06\x06\x07\x01\x02\x02\x03\x02\x03\x03\x04\x02\x03\x03\x04\x03\x04\x04\x05\x02\x03\x03\x04\x03\x04\x04\x05\x03\x04\x04\x05\x04\x05\x05\x06\x02\x03\x03\x04\x03\x04\x04\x05\x03\x04\x04\x05\x04\x05\x05\x06\x03\x04\x04\x05\x04\x05\x05\x06\x04\x05\x05\x06\x05\x06\x06\x07\x02\x03\x03\x04\x03\x04\x04\x05\x03\x04\x04\x05\x04\x05\x05\x06\x03\x04\x04\x05\x04\x05\x05\x06\x04\x05\x05\x06\x05\x06\x06\x07\x03\x04\x04\x05\x04\x05\x05\x06\x04\x05\x05\x06\x05\x06\x06\x07\x04\x05\x05\x06\x05\x06\x06\x07\x05\x06\x06\x07\x06\x07\x07\x08'
def run(data):
 lt=LT+b'\xff'*81;rl=RLT+b'\xff'*81;lg=LOG;pc=PCNT
 al_all=[None]*5+[{},{},{},{}]
 w=data[::2];out=b"";i=0
 while i<len(w):
  n=w[i]-48;cl=w[i+1:(i:=i+1+4*n)];full=(1<<n)-1
  al=al_all[n];ag=al.get
  ri0,ci0=[[(a-48 or 17)*2304|(b-48 or 17)*589824 for a,b in zip(x,y)] for x,y in ((cl[3*n:],cl[n:2*n]),(cl[:n],cl[2*n:3*n]))]
  for q,rev,u in zip(b"\0\1\0\1\0",b"\0\xff\xff\0\xff",(550,3200,200,4000,999999999)):
   ri,ci=(ci0,ri0) if q else (ri0,ci0)
   g=[0]*(n+1);t=0;rs=ri[:];cs=ci[:]
   h=n;L=0;M=C=full;E=[None]*n;Bc=[None]*n;cs0=cs[:];rs0=rs[:];cs1=cs[:]
   sk=[];res=False
   while True:
    while True:
     if not M:
      g[h]=L
      if h==2:g[1]=((1<<(n*n))-1)^sum(g);res=True;break
      h-=1;L=0;M=C=full;E=[None]*n;Bc=E[:];cs0=cs[:];continue
     z=9;m=M;B=0;rb=0
     while m:
      r=lg[(b:=m&-m)];m^=b
      if (d:=E[r]) is None:
       st=rs[r];mm=d=ag(st)
       if d is None:
        occ=st&255;d=full^occ;d&=lt[(st>>8&255)+lg[occ&-occ]];d&=rl[(st>>16)+n-occ.bit_length()]>>(8-n);al[st]=d;mm=d
       while mm:
        cc=lg[(bb:=mm&-mm)];mm^=bb
        if (bc:=Bc[cc]) is None:
         st=cs0[cc];bc=ag(st)
         if bc is None:
          occ=st&255;bc=full^occ;bc&=lt[(st>>8&255)+lg[occ&-occ]];bc&=rl[(st>>16)+n-occ.bit_length()]>>(8-n);al[st]=bc
         Bc[cc]=bc
        if not bc&b:d^=bb
       E[r]=d
      d&=C
      if (cnt:=pc[d])<z or cnt==z and n==8 and d^rev<B^rev:
       B=d;z=cnt;rb=b
       if cnt<2:break
     t+=1
     if t>u:res=None;break
     if not z:res=False;break
     r=lg[rb]
     if z>1:
      d=B^(b:=1<<(B.bit_length()-1) if rev else B&-B);c=lg[b]
      ors=rs[r];ocs=cs[c]
      sk.append((h,L,M,C,E,Bc,cs0,rs0,cs1,d,rb,r,c,ors,ocs))
      if h>2:
       rs[r]=ors+b-(((ors&255)&b-1==0)*2304)-((ors&255<b)*589824)
       cs[c]=ocs+rb-(((ocs&255)&rb-1==0)*2304)-((ocs&255<rb)*589824)
      L|=b<<r*n;M^=rb;C^=b;rs0=rs[:];cs1=cs[:];continue
     c=lg[b:=B]
     if h>2:
      ors=rs[r];ocs=cs[c]
      rs[r]=ors+b-(((ors&255)&b-1==0)*2304)-((ors&255<b)*589824)
      cs[c]=ocs+rb-(((ocs&255)&rb-1==0)*2304)-((ocs&255<rb)*589824)
     L|=b<<r*n;M^=rb;C^=b
    if res is not True:rs[:]=rs0;cs[:]=cs1
    while sk:
     h,L,M,C,E,Bc,cs0,rs0,cs1,d,rb,r,c,ors,ocs=sk.pop()
     rs[r]=ors;cs[c]=ocs
     if res is not False:continue
     if d:
      d^=(b:=1<<(d.bit_length()-1) if rev else d&-d);c=lg[b]
      ors=rs[r];ocs=cs[c]
      sk.append((h,L,M,C,E,Bc,cs0,rs0,cs1,d,rb,r,c,ors,ocs))
      if h>2:
       rs[r]=ors+b-(((ors&255)&b-1==0)*2304)-((ors&255<b)*589824)
       cs[c]=ocs+rb-(((ocs&255)&rb-1==0)*2304)-((ocs&255<rb)*589824)
      L|=b<<r*n;M^=rb;C^=b;rs0=rs[:];cs1=cs[:];break
     rs[:]=rs0;cs[:]=cs1;res=False
    else:break
   if res is None:continue
   if not res:raise ValueError
   grid=bytearray(b"\n"*n*(n+1))
   for h,B in enumerate(g):
    while B:
     i2=(B&-B).bit_length()-1;B^=1<<i2
     grid[(i2%n)*(n+1)+i2//n if q else i2+i2//n]=48+h
   out+=grid;break
 return out
if __name__=="__main__":
 v=run(read(open((idir:=environ.get(b"MAKEFUN_INPUT_DIR",b"/input"))+b"/"+(name:=listdir(idir)[0]),0),65536))
 fd=open((environ.get(b"MAKEFUN_OUTPUT_DIR",b"/output"))+b"/"+name[:-3]+b".out",577,420)
 while v:v=v[write(fd,v):]
 _exit(0)
