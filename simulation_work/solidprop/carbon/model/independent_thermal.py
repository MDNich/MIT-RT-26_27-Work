"""Independent conservative radial finite-volume check of the normalized pulse."""
import numpy as np,json
from scipy.linalg import eigh_tridiagonal
from pathlib import Path
root=Path(__file__).resolve().parents[1]
ri=.0650875;rj=.0714375;ro=rj+.0076962;L=.001;n=200
edges=np.r_[np.linspace(ri,rj,n+1),np.linspace(rj,ro,n+1)[1:]]
r=(edges[:-1]+edges[1:])/2;k=np.r_[np.full(n,.3),np.full(n,.5)]
C=np.pi*(edges[1:]**2-edges[:-1]**2)*L*np.r_[np.full(n,1400*1200),np.full(n,1562*900)]
g=2*np.pi*L/(np.log(edges[1:-1]/r[:-1])/k[:-1]+np.log(r[1:]/edges[1:-1])/k[1:])
g0=2*np.pi*.3*L/np.log(r[0]/ri)
diag=np.r_[g0+g[0],g[:-1]+g[1:],g[-1]]/C
off=-g/np.sqrt(C[:-1]*C[1:])
w,V=eigh_tridiagonal(diag,off);sc=np.sqrt(C)
a0=V.T@(-100*sc)
def first(t):return 100+(V@(np.exp(-w*t)*a0))/sc
T10=first(10);a10=V.T@(sc*T10)
def second(t):return (V@(np.exp(-w*(t-10))*a10))/sc
# Exact integration in this semi-discrete FV model, no quadrature approximation.
I1=1000+(V@((1-np.exp(-w*10))/w*a0))/sc
I2=(V@((1-np.exp(-w*110))/w*a10))/sc
qin=g0*(100*10-I1[0]-I2[0]);energy=float(C@second(120))
times=np.arange(.25,120.001,.25);values=[]
resleft=np.log(rj/r[n-1])/.3;resright=np.log(r[n]/rj)/.5
for t in times:
 T=first(t) if t<=10 else second(t)
 interface=(resright*T[n-1]+resleft*T[n])/(resleft+resright)
 values.append([t,25+interface,25+T[-1]])
a=np.array(values)
np.savetxt(root/'validation/independent_thermal.csv',a,delimiter=',',header='time_s,interface_C,outer_C',comments='')
i=a[:,1].argmax();native=np.genfromtxt(root/'runs/thermal_time_001/thermal_history.csv',delimiter=',')[:,:5]
r={'kind':'Independent conservative finite-volume, exact semi-discrete time integration','cells':2*n,'interface_peak_rise_K':float(a[i,1]-25),'peak_time_s':float(a[i,0]),'outer_rise_at120_K':float(a[-1,2]-25),'integrated_net_heat_J':float(qin),'stored_energy_at120_J':energy,'relative_energy_imbalance':float(abs(qin-energy)/abs(energy)),'native_peak_relative_difference':float(abs((native[:,1].max()-25)/(a[i,1]-25)-1))}
assert r['relative_energy_imbalance']<1e-7
assert r['native_peak_relative_difference']<.01
(root/'validation/independent_thermal.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
