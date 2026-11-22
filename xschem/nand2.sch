v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {nand2: all devices 2 / 0.28 um} -100 -150 0 0 0.3 0.3 {}
N 20 -30 20 -60 {}
N 20 -60 130 -60 {}
N 130 -60 240 -60 {}
N 240 -60 240 -30 {}
N 20 30 20 65 {}
N 20 65 20 100 {}
N 240 30 240 65 {}
N 240 65 20 65 {}
N 20 160 20 230 {}
N -20 0 -20 65 {}
N -20 65 -20 130 {}
N 240 65 300 65 {}
N -20 65 -60 65 {}
N -20 260 -60 260 {}
N 130 -60 130 -90 {}
N 20 290 20 320 {}
N 200 0 180 0 {}
C {symbols/pfet3_03v3.sym} 0 0 0 0 {name=MP1
W=2u
L=0.28u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 220 0 0 0 {name=MP2
W=2u
L=0.28u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 0 130 0 0 {name=MN1
W=2u
L=0.28u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 0 260 0 0 {name=MN2
W=2u
L=0.28u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {dsm_opin.sym} 300 65 0 0 {name=p1
lab=y}
C {dsm_ipin.sym} -60 65 0 1 {name=p2
lab=a}
C {dsm_ipin.sym} -60 260 0 1 {name=p3
lab=b}
C {dsm_iopin.sym} 130 -90 0 1 {name=p4
lab=vdd}
C {dsm_iopin.sym} 20 320 0 1 {name=p5
lab=vss}
C {dsm_lab.sym} 180 0 0 1 {name=l6
lab=b}
