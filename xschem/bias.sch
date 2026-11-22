v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {bias: beta multiplier (10 uA at tt) with startup, mirrored into diode replicas} -620 -230 0 0 0.34 0.34 {}
T {Replicas run at OTA1's current density, so OTA2 (1/4 width) shares every voltage. vcp/vcn: wide-swing cascode bias (1/16 width). vbn0: CMFB reference.} -620 -195 0 0 0.22 0.22 {}
T {Startup: st is pulled up by MS1 while the loop is off; MS3 then drags n2 down and n1 up. Once n1 is up, MS2 pulls st low.} -620 -170 0 0 0.22 0.22 {}
N 20 30 20 110 {}
N 20 110 20 180 {}
N 20 180 20 200 {}
N -20 230 -20 180 {}
N -20 180 20 180 {}
N 280 30 280 50 {}
N 280 50 280 110 {}
N 280 110 280 200 {}
N 240 0 240 50 {}
N 240 50 280 50 {}
N 280 260 280 300 {}
N -500 30 -500 115 {}
N -500 115 -500 200 {}
N -500 115 -280 115 {}
N -500 115 -501 115 {}
N 20 110 21 110 {}
N 280 110 281 110 {}
N 580 30 580 115 {}
N 580 115 580 180 {}
N 580 180 580 200 {}
N 540 230 540 180 {}
N 540 180 580 180 {}
N 580 115 630 115 {}
N 840 30 840 115 {}
N 840 115 840 180 {}
N 840 180 840 200 {}
N 800 230 800 180 {}
N 800 180 840 180 {}
N 840 115 890 115 {}
N 1100 30 1100 115 {}
N 1100 115 1100 180 {}
N 1100 180 1100 200 {}
N 1060 230 1060 180 {}
N 1060 180 1100 180 {}
N 1100 115 1150 115 {}
N 1360 30 1360 50 {}
N 1360 50 1360 115 {}
N 1360 115 1360 200 {}
N 1320 0 1320 50 {}
N 1320 50 1360 50 {}
N 1360 115 1410 115 {}
N 1620 30 1620 50 {}
N 1620 50 1620 115 {}
N 1620 115 1620 200 {}
N 1580 0 1580 50 {}
N 1580 50 1620 50 {}
N 1620 115 1670 115 {}
N -500 -60 20 -60 {}
N 20 -60 280 -60 {}
N 280 -60 580 -60 {}
N 580 -60 840 -60 {}
N 840 -60 1100 -60 {}
N 1100 -60 1360 -60 {}
N 1360 -60 1620 -60 {}
N -500 -30 -500 -60 {}
N 20 -30 20 -60 {}
N 280 -30 280 -60 {}
N 580 -30 580 -60 {}
N 840 -30 840 -60 {}
N 1100 -30 1100 -60 {}
N 1360 -30 1360 -60 {}
N 1620 -30 1620 -60 {}
N -500 400 20 400 {}
N 20 400 280 400 {}
N 280 400 580 400 {}
N 580 400 840 400 {}
N 840 400 1100 400 {}
N 1100 400 1360 400 {}
N 1360 400 1620 400 {}
N -500 260 -500 400 {}
N 20 260 20 400 {}
N 580 260 580 400 {}
N 840 260 840 400 {}
N 1100 260 1100 400 {}
N 1360 260 1360 400 {}
N 1620 260 1620 400 {}
N 280 360 280 400 {}
N -560 -60 -561 -60 {}
N -560 400 -561 400 {}
N -560 -60 -500 -60 {}
N -560 400 -500 400 {}
N -20 0 -40 0 {}
N 240 230 220 230 {}
N 260 330 240 330 {}
N -540 0 -560 0 {}
N -540 230 -560 230 {}
N -240 85 -240 65 {}
N -240 145 -240 165 {}
N 540 0 520 0 {}
N 800 0 780 0 {}
N 1060 0 1040 0 {}
N 1320 230 1300 230 {}
N 1580 230 1560 230 {}
C {symbols/pfet3_03v3.sym} 0 0 0 0 {name=MB4
W=20u
L=2u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 0 230 0 0 {name=MB1
W=10u
L=2u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 260 0 0 0 {name=MB3
W=20u
L=2u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 260 230 0 0 {name=MB2
W=10u
L=2u
nf=1
m=4
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/ppolyf_u_1k.sym} 280 330 0 0 {name=XRB
W=2e-6
L=15.8e-6
m=1
model=ppolyf_u_1k
spiceprefix=X}
C {symbols/pfet3_03v3.sym} -520 0 0 0 {name=MS1
W=0.5u
L=20u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} -520 230 0 0 {name=MS2
W=2u
L=1u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} -260 115 0 0 {name=MS3
W=1u
L=1u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 560 0 0 0 {name=MPT
W=20u
L=2u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 560 230 0 0 {name=MRT
W=2.75u
L=1u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 820 0 0 0 {name=MPN
W=20u
L=2u
nf=1
m=1
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 820 230 0 0 {name=MRN
W=10u
L=8u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 1080 0 0 0 {name=MPC
W=20u
L=2u
nf=1
m=2
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 1080 230 0 0 {name=MRNC
W=0.3125u
L=0.5u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 1340 0 0 0 {name=MRP
W=8.75u
L=4u
nf=1
m=2
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 1340 230 0 0 {name=MNP
W=10u
L=2u
nf=1
m=1
body=vss
model=nfet_03v3
spiceprefix=X}
C {symbols/pfet3_03v3.sym} 1600 0 0 0 {name=MRPC
W=0.53125u
L=0.5u
nf=1
m=2
body=vdd
model=pfet_03v3
spiceprefix=X}
C {symbols/nfet3_03v3.sym} 1600 230 0 0 {name=MNC
W=10u
L=2u
nf=1
m=2
body=vss
model=nfet_03v3
spiceprefix=X}
C {dsm_lab.sym} -501 115 0 1 {name=l1
lab=st}
C {dsm_lab.sym} 21 110 0 0 {name=l2
lab=n1}
C {dsm_lab.sym} 281 110 0 0 {name=l3
lab=n2}
C {dsm_opin.sym} 630 115 0 0 {name=p4
lab=vbt}
C {dsm_opin.sym} 890 115 0 0 {name=p5
lab=vbn0}
C {dsm_opin.sym} 1150 115 0 0 {name=p6
lab=vcn}
C {dsm_opin.sym} 1410 115 0 0 {name=p7
lab=vbp}
C {dsm_opin.sym} 1670 115 0 0 {name=p8
lab=vcp}
C {dsm_iopin.sym} -561 -60 0 1 {name=p9
lab=vdd}
C {dsm_iopin.sym} -561 400 0 1 {name=p10
lab=vss}
C {dsm_lab.sym} -40 0 0 1 {name=l11
lab=n2}
C {dsm_lab.sym} 220 230 0 1 {name=l12
lab=n1}
C {dsm_lab.sym} 240 330 0 1 {name=l13
lab=vss}
C {dsm_lab.sym} -560 0 0 1 {name=l14
lab=vss}
C {dsm_lab.sym} -560 230 0 1 {name=l15
lab=n1}
C {dsm_lab.sym} -240 65 0 0 {name=l16
lab=n2}
C {dsm_lab_b.sym} -240 165 0 0 {name=l17
lab=n1}
C {dsm_lab.sym} 520 0 0 1 {name=l18
lab=n2}
C {dsm_lab.sym} 780 0 0 1 {name=l19
lab=n2}
C {dsm_lab.sym} 1040 0 0 1 {name=l20
lab=n2}
C {dsm_lab.sym} 1300 230 0 1 {name=l21
lab=n1}
C {dsm_lab.sym} 1560 230 0 1 {name=l22
lab=n1}
