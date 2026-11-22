v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {invs: inverter, NMOS 0.5 / 0.28 um, PMOS 1 / 0.28 um} -80 -110 0 0 0.3 0.3 {}
N 20 30 20 60 {}
N 20 60 20 90 {}
N -20 0 -20 60 {}
N -20 60 -20 120 {}
N 20 60 80 60 {}
N -20 60 -60 60 {}
N 20 -30 20 -60 {}
N 20 150 20 180 {}
C {symbols/pfet3_03v3.sym} 0 0 0 0 {name=MP
W=1u
L=0.28u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 0 120 0 0 {name=MN
W=0.5u
L=0.28u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {dsm_opin.sym} 80 60 0 0 {name=p1
lab=y}
C {dsm_ipin.sym} -60 60 0 1 {name=p2
lab=a}
C {dsm_iopin.sym} 20 -60 0 1 {name=p3
lab=vdd}
C {dsm_iopin.sym} 20 180 0 1 {name=p4
lab=vss}
