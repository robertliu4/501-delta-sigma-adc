v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {nor2: NMOS 1 / 0.28 um, PMOS 4 / 0.28 um (series PMOS sized up)} -100 -110 0 0 0.3 0.3 {}
N 20 30 20 100 {}
N 20 160 20 210 {}
N 20 210 20 260 {}
N 20 210 240 210 {}
N 240 210 240 260 {}
N 20 320 20 350 {}
N 20 350 130 350 {}
N 130 350 240 350 {}
N 240 350 240 320 {}
N 240 210 300 210 {}
N -20 0 -60 0 {}
N -20 130 -60 130 {}
N 20 -30 20 -60 {}
N 130 350 130 380 {}
N -20 290 -40 290 {}
N 200 290 180 290 {}
C {symbols/pfet3_03v3.sym} 0 0 0 0 {name=MP1
W=4u
L=0.28u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 0 130 0 0 {name=MP2
W=4u
L=0.28u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 0 290 0 0 {name=MN1
W=1u
L=0.28u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 220 290 0 0 {name=MN2
W=1u
L=0.28u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {dsm_opin.sym} 300 210 0 0 {name=p1
lab=y}
C {dsm_ipin.sym} -60 0 0 1 {name=p2
lab=a}
C {dsm_ipin.sym} -60 130 0 1 {name=p3
lab=b}
C {dsm_iopin.sym} 20 -60 0 1 {name=p4
lab=vdd}
C {dsm_iopin.sym} 130 380 0 1 {name=p5
lab=vss}
C {dsm_lab.sym} -40 290 0 1 {name=l6
lab=a}
C {dsm_lab.sym} 180 290 0 1 {name=l7
lab=b}
