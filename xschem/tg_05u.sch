v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {tg_05u: transmission gate, NMOS 0.5 / 0.28 um, PMOS 1 / 0.28 um} -60 -150 0 0 0.3 0.3 {}
T {closed while c is high (cb = complement)} -60 -122 0 0 0.22 0.22 {}
N 20 -30 20 -70 {}
N 280 30 280 70 {}
N 20 30 20 70 {}
N 280 -30 280 -70 {}
N -20 0 -60 0 {}
N 240 0 200 0 {}
C {symbols/nfet3_03v3.sym} 0 0 0 0 {name=MN
W=0.5u
L=0.28u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 260 0 0 0 {name=MP
W=1u
L=0.28u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {dsm_iopin.sym} 20 -70 0 1 {name=p1
lab=a}
C {dsm_lab_b.sym} 280 70 0 0 {name=l2
lab=a}
C {dsm_iopin.sym} 20 70 0 1 {name=p3
lab=b}
C {dsm_lab.sym} 280 -70 0 0 {name=l4
lab=b}
C {dsm_ipin.sym} -60 0 0 1 {name=p5
lab=c}
C {dsm_ipin.sym} 200 0 0 1 {name=p6
lab=cb}
C {dsm_iopin.sym} 480 -40 0 1 {name=p7
lab=vdd}
C {dsm_iopin.sym} 480 40 0 1 {name=p8
lab=vss}
