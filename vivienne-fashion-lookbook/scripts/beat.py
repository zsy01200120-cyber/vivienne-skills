"""Generate a self-contained rhythmic guide, with no source recording."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
def score(path,seconds):
    sr=44100
    data=np.zeros((round(seconds*sr),2));rng=np.random.default_rng(21)
    beat=.47725
    def add(at,x,pan=0):
        n=round(at*sr);part=data[n:n+len(x)]
        if len(part):part+=x[:len(part),None]*np.array([1-pan,1+pan])
    t=np.arange(sr)/sr;pi=np.pi
    tick=sosfilt(butter(2,7600,'highpass',fs=sr,output='sos'),rng.standard_normal(sr))
    kick=np.sin(2*pi*(50*t+2.3*(1-np.exp(-t*51))))*np.exp(-12*t)*.63
    clap=sosfilt(butter(2,[1300,9200],btype='bandpass',fs=sr,output='sos'),rng.standard_normal(sr))*.126*np.exp(-26*t)
    for i in range(int(seconds/beat)+1):
        at=i*beat+.012
        root=[39,43,46,41][i//4%4];freq=440*2**((root-69)/12)
        if i%32 not in (30,31):add(at,kick*(.71 if i<4 else 1))
        if i%2:add(at,clap)
        add(at+beat/2,tick*np.exp(-t*(22 if i%4==3 else 46))*.095,.18*(-1)**i)
        add(at+beat/2,np.sin(2*pi*t*freq)*np.exp(-12*t)*(1-np.exp(-280*t))*.23)
        if i%4 in (0,2) or i%16>11:
            f=freq*2**([12,19,24,26][(i//2+i//8)%4]/12)
            key=np.sin(2*pi*f*t+.43*np.sin(2*pi*f*2*t)*np.exp(-6*t))*np.exp(-4.2*t)*(1-np.exp(-130*t))*.13
            add(at,key,-.25);add(at+beat*.75,key*.38,.32)
    n=round(.03*sr);data[:n]*=np.linspace(0,1,n)[:,None];data[-n:]*=np.linspace(1,0,n)[:,None]
    wavfile.write(path,sr,np.int16(data*28000/max(1,np.max(abs(data)))))
