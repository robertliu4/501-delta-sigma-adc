v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {comp: StrongARM latch, matched inverters, NOR SR latch (3.3 V devices)} -300 -200 0 0 0.34 0.34 {}
T {clk high evaluates, clk low resets outp/outn/a/b to vdd. inp > inn: a, then outn, falls first -> sn high -> q = 1.} -300 -165 0 0 0.22 0.22 {}
T {The inverters give outp and outn identical loads; a NAND latch hung on them directly gave 20-50 mV of hysteresis.} -300 -140 0 0 0.22 0.22 {}
N -200 -30 -200 -60 {}
N -200 -60 20 -60 {}
N 20 -60 260 -60 {}
N 260 -60 500 -60 {}
N 500 -60 720 -60 {}
N 720 -60 720 -30 {}
N 20 -30 20 -60 {}
N 500 -30 500 -60 {}
N 20 30 20 75 {}
N 20 75 20 130 {}
N -200 30 -200 75 {}
N -200 75 20 75 {}
N 500 30 500 75 {}
N 500 75 500 130 {}
N 720 30 720 75 {}
N 720 75 500 75 {}
N 20 190 20 255 {}
N 20 255 20 300 {}
N -200 230 -200 255 {}
N -200 255 20 255 {}
N 500 190 500 255 {}
N 500 255 500 300 {}
N 720 230 720 255 {}
N 720 255 500 255 {}
N 20 360 20 400 {}
N 20 400 280 400 {}
N 280 400 500 400 {}
N 500 400 500 360 {}
N 280 440 280 400 {}
N 20 75 21 75 {}
N 500 75 499 75 {}
N 20 255 21 255 {}
N 500 255 499 255 {}
N 280 400 280 399 {}
N -20 330 -60 330 {}
N 540 330 580 330 {}
N 240 470 200 470 {}
N 260 -60 260 -90 {}
N 280 500 280 530 {}
N 1000 0 1060 0 {}
N 1060 0 1120 0 {}
N 1000 200 1060 200 {}
N 1060 200 1120 200 {}
N 1060 0 1060 -1 {}
N 1060 200 1060 199 {}
N 1200 10 1260 10 {}
N 1200 210 1260 210 {}
N -20 0 -40 0 {}
N -20 160 -40 160 {}
N -240 0 -260 0 {}
N -240 200 -260 200 {}
N -200 170 -200 150 {}
N 540 0 560 0 {}
N 540 160 560 160 {}
N 760 0 780 0 {}
N 760 200 780 200 {}
N 720 170 720 150 {}
N 920 0 900 0 {}
N 960 -30 960 -50 {}
N 960 30 960 50 {}
N 920 200 900 200 {}
N 960 170 960 150 {}
N 960 230 960 250 {}
N 1120 20 1100 20 {}
N 1160 -20 1160 -40 {}
N 1160 40 1160 60 {}
N 1120 220 1100 220 {}
N 1160 180 1160 160 {}
N 1160 240 1160 260 {}
C {symbols/pfet3_03v3.sym} 0 0 0 0 {name=M5
W=2u
L=0.28u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 0 160 0 0 {name=M3
W=2u
L=0.28u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 0 330 0 0 {name=M1
W=4u
L=0.5u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} -220 0 0 0 {name=M7
W=1u
L=0.28u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} -220 200 0 0 {name=M9
W=1u
L=0.28u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 520 0 0 1 {name=M6
W=2u
L=0.28u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 520 160 0 1 {name=M4
W=2u
L=0.28u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 520 330 0 1 {name=M2
W=4u
L=0.5u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 740 0 0 1 {name=M8
W=1u
L=0.28u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 740 200 0 1 {name=M10
W=1u
L=0.28u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 260 470 0 0 {name=MT
W=4u
L=0.28u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {invs.sym} 960 0 0 0 {name=XB1}
C {invs.sym} 960 200 0 0 {name=XB2}
C {nor2.sym} 1160 10 0 0 {name=XN1}
C {nor2.sym} 1160 210 0 0 {name=XN2}
C {dsm_lab.sym} 21 75 0 0 {name=l1
lab=outn}
C {dsm_lab.sym} 499 75 0 1 {name=l2
lab=outp}
C {dsm_lab.sym} 21 255 0 0 {name=l3
lab=a}
C {dsm_lab.sym} 499 255 0 1 {name=l4
lab=b}
C {dsm_lab.sym} 280 399 0 0 {name=l5
lab=t}
C {dsm_ipin.sym} -60 330 0 1 {name=p6
lab=inp}
C {dsm_ipin.sym} 580 330 0 0 {name=p7
lab=inn}
C {dsm_ipin.sym} 200 470 0 1 {name=p8
lab=clk}
C {dsm_iopin.sym} 260 -90 0 1 {name=p9
lab=vdd}
C {dsm_iopin.sym} 280 530 0 1 {name=p10
lab=vss}
C {dsm_lab.sym} 1060 -1 0 0 {name=l11
lab=sp}
C {dsm_lab.sym} 1060 199 0 0 {name=l12
lab=sn}
C {dsm_opin.sym} 1260 10 0 0 {name=p13
lab=q}
C {dsm_opin.sym} 1260 210 0 0 {name=p14
lab=qb}
C {dsm_lab.sym} -40 0 0 1 {name=l15
lab=outp}
C {dsm_lab.sym} -40 160 0 1 {name=l16
lab=outp}
C {dsm_lab.sym} -260 0 0 1 {name=l17
lab=clk}
C {dsm_lab.sym} -260 200 0 1 {name=l18
lab=clk}
C {dsm_lab.sym} -200 150 0 0 {name=l19
lab=vdd}
C {dsm_lab.sym} 560 0 0 0 {name=l20
lab=outn}
C {dsm_lab.sym} 560 160 0 0 {name=l21
lab=outn}
C {dsm_lab.sym} 780 0 0 0 {name=l22
lab=clk}
C {dsm_lab.sym} 780 200 0 0 {name=l23
lab=clk}
C {dsm_lab.sym} 720 150 0 0 {name=l24
lab=vdd}
C {dsm_lab.sym} 900 0 0 1 {name=l25
lab=outp}
C {dsm_lab.sym} 960 -50 0 0 {name=l26
lab=vdd}
C {dsm_lab_b.sym} 960 50 0 0 {name=l27
lab=vss}
C {dsm_lab.sym} 900 200 0 1 {name=l28
lab=outn}
C {dsm_lab.sym} 960 150 0 0 {name=l29
lab=vdd}
C {dsm_lab_b.sym} 960 250 0 0 {name=l30
lab=vss}
C {dsm_lab.sym} 1100 20 0 1 {name=l31
lab=qb}
C {dsm_lab.sym} 1160 -40 0 0 {name=l32
lab=vdd}
C {dsm_lab_b.sym} 1160 60 0 0 {name=l33
lab=vss}
C {dsm_lab.sym} 1100 220 0 1 {name=l34
lab=q}
C {dsm_lab.sym} 1160 160 0 0 {name=l35
lab=vdd}
C {dsm_lab_b.sym} 1160 260 0 0 {name=l36
lab=vss}
