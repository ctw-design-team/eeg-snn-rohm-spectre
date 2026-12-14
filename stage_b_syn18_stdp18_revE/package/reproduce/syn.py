from sim import *
def inv(n,a,y,vdd='vdd',gnd='0',wp=.66,wn=.44,lp=.18,ln=.18):
    return [mos(n+'_p',y,a,vdd,vdd,'P',wp,lp),mos(n+'_n',y,a,gnd,gnd,'N',wn,ln)]
def nand(n,inputs,y,vdd='vdd',gnd='0',wp=.66,wn=.66,l=.18):
    z=[]
    for j,a in enumerate(inputs):
        z.append(mos(f'{n}_p{j+1}',y,a,vdd,vdd,'P',wp,l))
        src=gnd if j==len(inputs)-1 else f'{n}_s{j+1}'
        d=y if j==0 else f'{n}_s{j}'
        z.append(mos(f'{n}_n{j+1}',d,a,src,gnd,'N',wn,l))
    return z

