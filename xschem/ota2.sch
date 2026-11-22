v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {ota2: fully differential folded cascode, NMOS input (OTA1 at 1/4 width; shares OTA1's bias voltages)} -120 -200 0 0 0.34 0.34 {}
T {inp up -> f1 down -> outn down: outn is the inverting output of inp. vbn comes from the switched-cap CMFB.} -120 -165 0 0 0.22 0.22 {}
T {Sizes are W per finger / L, x m fingers (from sim/ngspice/dsm_net.py).} -120 -140 0 0 0.22 0.22 {}
N 20 -30 20 -60 {}
N 20 -60 450 -60 {}
N 450 -60 880 -60 {}
N 880 -60 880 -30 {}
N 20 30 20 65 {}
N 20 65 20 100 {}
N 880 30 880 65 {}
N 880 65 880 100 {}
N 320 180 320 65 {}
N 320 65 20 65 {}
N 580 180 580 65 {}
N 580 65 880 65 {}
N 20 160 20 210 {}
N 20 210 20 260 {}
N 880 160 880 210 {}
N 880 210 880 260 {}
N 20 320 20 350 {}
N 20 350 20 390 {}
N 880 320 880 350 {}
N 880 350 880 390 {}
N 320 240 320 280 {}
N 320 280 470 280 {}
N 470 280 580 280 {}
N 580 280 580 240 {}
N 470 310 470 280 {}
N 20 450 20 490 {}
N 20 490 450 490 {}
N 450 490 470 490 {}
N 470 490 880 490 {}
N 880 490 880 450 {}
N 470 370 470 490 {}
N 20 210 -70 210 {}
N 880 210 970 210 {}
N 280 210 240 210 {}
N 620 210 660 210 {}
N 430 340 390 340 {}
N -20 0 -60 0 {}
N -20 130 -60 130 {}
N -20 290 -60 290 {}
N -20 420 -60 420 {}
N 450 -60 450 -90 {}
N 450 490 450 520 {}
N 20 65 19 65 {}
N 880 65 881 65 {}
N 20 350 19 350 {}
N 880 350 881 350 {}
N 470 280 470 279 {}
N 920 0 940 0 {}
N 920 130 940 130 {}
N 920 290 940 290 {}
N 920 420 940 420 {}
C {symbols/pfet3_03v3.sym} 0 0 0 0 {name=MP3
W=8.75u
L=4u
nf=1
m=2
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 0 130 0 0 {name=MP5
W=4.25u
L=0.5u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 0 290 0 0 {name=MN5
W=1.25u
L=0.5u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 0 420 0 0 {name=MN3
W=5u
L=8u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 900 0 0 1 {name=MP4
W=8.75u
L=4u
nf=1
m=2
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 900 130 0 1 {name=MP6
W=4.25u
L=0.5u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 900 290 0 1 {name=MN6
W=1.25u
L=0.5u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 900 420 0 1 {name=MN4
W=5u
L=8u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 300 210 0 0 {name=M1
W=7.5u
L=2u
nf=1
m=2
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 600 210 0 1 {name=M2
W=7.5u
L=2u
nf=1
m=2
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 450 340 0 0 {name=MT
W=2.75u
L=1u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {dsm_opin.sym} -70 210 0 1 {name=p1
lab=outn}
C {dsm_opin.sym} 970 210 0 0 {name=p2
lab=outp}
C {dsm_ipin.sym} 240 210 0 1 {name=p3
lab=inp}
C {dsm_ipin.sym} 660 210 0 0 {name=p4
lab=inn}
C {dsm_ipin.sym} 390 340 0 1 {name=p5
lab=vbt}
C {dsm_ipin.sym} -60 0 0 1 {name=p6
lab=vbp}
C {dsm_ipin.sym} -60 130 0 1 {name=p7
lab=vcp}
C {dsm_ipin.sym} -60 290 0 1 {name=p8
lab=vcn}
C {dsm_ipin.sym} -60 420 0 1 {name=p9
lab=vbn}
C {dsm_iopin.sym} 450 -90 0 1 {name=p10
lab=vdd}
C {dsm_iopin.sym} 450 520 0 1 {name=p11
lab=vss}
C {dsm_lab.sym} 19 65 0 1 {name=l12
lab=f1}
C {dsm_lab.sym} 881 65 0 0 {name=l13
lab=f2}
C {dsm_lab.sym} 19 350 0 1 {name=l14
lab=b1}
C {dsm_lab.sym} 881 350 0 0 {name=l15
lab=b2}
C {dsm_lab.sym} 470 279 0 0 {name=l16
lab=tail}
C {dsm_lab.sym} 940 0 0 0 {name=l17
lab=vbp}
C {dsm_lab.sym} 940 130 0 0 {name=l18
lab=vcp}
C {dsm_lab.sym} 940 290 0 0 {name=l19
lab=vcn}
C {dsm_lab.sym} 940 420 0 0 {name=l20
lab=vbn}
