v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {Reference ladder from VDPWR, 30 uA (ideal R for now; ppolyf_u_1k in layout)} -60 -120 0 0 0.24 0.24 {}
T {VREFP 2.65 V, VCM 1.65 V, VREFN 0.65 V at 3.3 V; 30 pF MOS decap per node} -60 -95 0 0 0.22 0.22 {}
T {DAC control: dacp = phi2d AND q, dacn = phi2d AND qb} 1420 200 0 0 0.22 0.22 {}
T {dsm_core: 2nd-order 1-bit fully differential switched-capacitor delta-sigma modulator (Boser-Wooley)} -120 -260 0 0 0.42 0.42 {}
T {x1[n+1] = x1 + 0.5(u - v), x2[n+1] = x2 + 0.5(x1 - v), v = sign(x2). Full scale +-1 V differential, fs = clk (2 MHz nominal). Output q = DOUT.} -120 -215 0 0 0.24 0.24 {}
T {Transistor-level sim: 80.6-81.9 dB SNDR with kT/C at 5 corners (sim/results/modulator.txt). Not yet here: IN_SEL test switches, ORDER1, rst_n inverter, output buffers.} -120 -188 0 0 0.22 0.22 {}
N 0 30 0 60 {}
N 0 60 0 90 {}
N 0 150 0 180 {}
N 0 180 0 210 {}
N 0 270 0 300 {}
N 0 300 0 330 {}
N 0 -30 0 -60 {}
N 0 390 0 420 {}
N 0 60 60 60 {}
N 60 60 120 60 {}
N 120 120 120 135 {}
N 60 60 60 59 {}
N 0 180 60 180 {}
N 60 180 120 180 {}
N 120 240 120 255 {}
N 60 180 60 179 {}
N 0 300 60 300 {}
N 60 300 120 300 {}
N 120 360 120 375 {}
N 60 300 60 299 {}
N 500 5 440 5 {}
N 500 35 400 35 {}
N 740 5 840 5 {}
N 840 5 940 5 {}
N 740 35 840 35 {}
N 840 35 940 35 {}
N 840 5 840 4 {}
N 840 35 840 36 {}
N 1180 5 1290 5 {}
N 1290 5 1400 5 {}
N 1180 35 1290 35 {}
N 1290 35 1400 35 {}
N 1290 5 1290 4 {}
N 1290 35 1290 36 {}
N 1600 5 1680 5 {}
N 1540 300 1575 300 {}
N 1575 300 1610 300 {}
N 1540 460 1575 460 {}
N 1575 460 1610 460 {}
N 1575 300 1575 299 {}
N 1575 460 1575 459 {}
N 1600 35 1630 35 {}
N 1500 655 1440 655 {}
N -120 760 -119 760 {}
N -120 800 -119 800 {}
N -121 760 -120 760 {}
N -121 800 -120 800 {}
N 120 530 100 530 {}
N 120 750 100 750 {}
N 210 580 230 580 {}
N 210 610 230 610 {}
N 210 640 230 640 {}
N 210 670 230 670 {}
N 210 700 230 700 {}
N 500 65 480 65 {}
N 500 95 480 95 {}
N 500 125 480 125 {}
N 500 155 480 155 {}
N 500 185 480 185 {}
N 500 215 480 215 {}
N 500 245 480 245 {}
N 500 275 480 275 {}
N 500 305 480 305 {}
N 500 335 480 335 {}
N 740 65 760 65 {}
N 740 95 760 95 {}
N 740 125 760 125 {}
N 740 155 760 155 {}
N 740 185 760 185 {}
N 740 215 760 215 {}
N 740 245 760 245 {}
N 740 275 760 275 {}
N 740 305 760 305 {}
N 740 335 760 335 {}
N 740 365 760 365 {}
N 740 395 760 395 {}
N 740 425 760 425 {}
N 740 455 760 455 {}
N 940 65 920 65 {}
N 940 95 920 95 {}
N 940 125 920 125 {}
N 940 155 920 155 {}
N 940 185 920 185 {}
N 940 215 920 215 {}
N 940 245 920 245 {}
N 940 275 920 275 {}
N 940 305 920 305 {}
N 940 335 920 335 {}
N 1180 65 1200 65 {}
N 1180 95 1200 95 {}
N 1180 125 1200 125 {}
N 1180 155 1200 155 {}
N 1180 185 1200 185 {}
N 1180 215 1200 215 {}
N 1180 245 1200 245 {}
N 1180 275 1200 275 {}
N 1180 305 1200 305 {}
N 1180 335 1200 335 {}
N 1180 365 1200 365 {}
N 1180 395 1200 395 {}
N 1180 425 1200 425 {}
N 1180 455 1200 455 {}
N 1400 65 1380 65 {}
N 1500 -45 1500 -65 {}
N 1500 115 1500 135 {}
N 1460 290 1440 290 {}
N 1460 310 1440 310 {}
N 1500 270 1500 250 {}
N 1500 330 1500 350 {}
N 1690 300 1710 300 {}
N 1650 270 1650 250 {}
N 1650 330 1650 350 {}
N 1460 450 1440 450 {}
N 1460 470 1440 470 {}
N 1500 430 1500 410 {}
N 1500 490 1500 510 {}
N 1690 460 1710 460 {}
N 1650 430 1650 410 {}
N 1650 490 1650 510 {}
N 1700 655 1720 655 {}
N 1700 685 1720 685 {}
N 1700 715 1720 715 {}
N 1700 745 1720 745 {}
N 1700 775 1720 775 {}
N 1700 805 1720 805 {}
N 1700 835 1720 835 {}
N 1700 865 1720 865 {}
N 1600 605 1600 585 {}
N 1600 915 1600 935 {}
C {dsm_res.sym} 0 0 0 0 {name=RL1
value=21666.7}
C {dsm_res.sym} 0 120 0 0 {name=RL2
value=33333.3}
C {dsm_res.sym} 0 240 0 0 {name=RL3
value=33333.3}
C {dsm_res.sym} 0 360 0 0 {name=RL4
value=21666.7}
C {dsm_cap.sym} 120 90 0 0 {name=CDP
value=30p}
C {dsm_cap.sym} 120 210 0 0 {name=CDM
value=30p}
C {dsm_cap.sym} 120 330 0 0 {name=CDN
value=30p}
C {bias.sym} 120 640 0 0 {name=XBIAS}
C {integrator1.sym} 620 230 0 0 {name=Xi1}
C {integrator2.sym} 1060 230 0 0 {name=Xi2}
C {comp.sym} 1500 35 0 0 {name=XCMP}
C {nand2.sym} 1500 300 0 0 {name=XA1}
C {inv.sym} 1650 300 0 0 {name=XA2}
C {nand2.sym} 1500 460 0 0 {name=XA3}
C {inv.sym} 1650 460 0 0 {name=XA4}
C {clkgen.sym} 1600 760 0 0 {name=XCG}
C {dsm_iopin.sym} 0 -60 0 1 {name=p1
lab=vdd}
C {dsm_iopin.sym} 0 420 0 1 {name=p2
lab=vss}
C {dsm_lab_b.sym} 120 135 0 0 {name=l3
lab=vss}
C {dsm_lab.sym} 60 59 0 0 {name=l4
lab=vrefp}
C {dsm_lab_b.sym} 120 255 0 0 {name=l5
lab=vss}
C {dsm_lab.sym} 60 179 0 0 {name=l6
lab=vcm}
C {dsm_lab_b.sym} 120 375 0 0 {name=l7
lab=vss}
C {dsm_lab.sym} 60 299 0 0 {name=l8
lab=vrefn}
C {dsm_ipin.sym} 440 5 0 1 {name=p9
lab=vinp}
C {dsm_ipin.sym} 400 35 0 1 {name=p10
lab=vinn}
C {dsm_lab.sym} 840 4 0 0 {name=l11
lab=outp1}
C {dsm_lab_b.sym} 840 36 0 0 {name=l12
lab=outn1}
C {dsm_lab.sym} 1290 4 0 0 {name=l13
lab=outp2}
C {dsm_lab_b.sym} 1290 36 0 0 {name=l14
lab=outn2}
C {dsm_opin.sym} 1680 5 0 0 {name=p15
lab=q}
C {dsm_lab.sym} 1575 299 0 0 {name=l16
lab=dacp_b}
C {dsm_lab.sym} 1575 459 0 0 {name=l17
lab=dacn_b}
C {dsm_lab.sym} 1630 35 0 0 {name=l18
lab=qb}
C {dsm_ipin.sym} 1440 655 0 1 {name=p19
lab=clk}
C {dsm_ipin.sym} -119 760 0 0 {name=p20
lab=rst}
C {dsm_ipin.sym} -119 800 0 0 {name=p21
lab=rst_b}
C {dsm_lab.sym} 100 530 0 1 {name=l22
lab=vdd}
C {dsm_lab.sym} 100 750 0 1 {name=l23
lab=vss}
C {dsm_lab.sym} 230 580 0 0 {name=l24
lab=vbt}
C {dsm_lab.sym} 230 610 0 0 {name=l25
lab=vbp}
C {dsm_lab.sym} 230 640 0 0 {name=l26
lab=vcp}
C {dsm_lab.sym} 230 670 0 0 {name=l27
lab=vcn}
C {dsm_lab.sym} 230 700 0 0 {name=l28
lab=vbn0}
C {dsm_lab.sym} 480 65 0 1 {name=l29
lab=vrefp}
C {dsm_lab.sym} 480 95 0 1 {name=l30
lab=vrefn}
C {dsm_lab.sym} 480 125 0 1 {name=l31
lab=vcm}
C {dsm_lab.sym} 480 155 0 1 {name=l32
lab=vbn0}
C {dsm_lab.sym} 480 185 0 1 {name=l33
lab=vbt}
C {dsm_lab.sym} 480 215 0 1 {name=l34
lab=vbp}
C {dsm_lab.sym} 480 245 0 1 {name=l35
lab=vcp}
C {dsm_lab.sym} 480 275 0 1 {name=l36
lab=vcn}
C {dsm_lab.sym} 480 305 0 1 {name=l37
lab=vdd}
C {dsm_lab.sym} 480 335 0 1 {name=l38
lab=vss}
C {dsm_lab.sym} 760 65 0 0 {name=l39
lab=ph1}
C {dsm_lab.sym} 760 95 0 0 {name=l40
lab=ph1_b}
C {dsm_lab.sym} 760 125 0 0 {name=l41
lab=ph1d}
C {dsm_lab.sym} 760 155 0 0 {name=l42
lab=ph1d_b}
C {dsm_lab.sym} 760 185 0 0 {name=l43
lab=ph2}
C {dsm_lab.sym} 760 215 0 0 {name=l44
lab=ph2_b}
C {dsm_lab.sym} 760 245 0 0 {name=l45
lab=ph2d}
C {dsm_lab.sym} 760 275 0 0 {name=l46
lab=ph2d_b}
C {dsm_lab.sym} 760 305 0 0 {name=l47
lab=dacp}
C {dsm_lab.sym} 760 335 0 0 {name=l48
lab=dacp_b}
C {dsm_lab.sym} 760 365 0 0 {name=l49
lab=dacn}
C {dsm_lab.sym} 760 395 0 0 {name=l50
lab=dacn_b}
C {dsm_lab.sym} 760 425 0 0 {name=l51
lab=rst}
C {dsm_lab.sym} 760 455 0 0 {name=l52
lab=rst_b}
C {dsm_lab.sym} 920 65 0 1 {name=l53
lab=vrefp}
C {dsm_lab.sym} 920 95 0 1 {name=l54
lab=vrefn}
C {dsm_lab.sym} 920 125 0 1 {name=l55
lab=vcm}
C {dsm_lab.sym} 920 155 0 1 {name=l56
lab=vbn0}
C {dsm_lab.sym} 920 185 0 1 {name=l57
lab=vbt}
C {dsm_lab.sym} 920 215 0 1 {name=l58
lab=vbp}
C {dsm_lab.sym} 920 245 0 1 {name=l59
lab=vcp}
C {dsm_lab.sym} 920 275 0 1 {name=l60
lab=vcn}
C {dsm_lab.sym} 920 305 0 1 {name=l61
lab=vdd}
C {dsm_lab.sym} 920 335 0 1 {name=l62
lab=vss}
C {dsm_lab.sym} 1200 65 0 0 {name=l63
lab=ph1}
C {dsm_lab.sym} 1200 95 0 0 {name=l64
lab=ph1_b}
C {dsm_lab.sym} 1200 125 0 0 {name=l65
lab=ph1d}
C {dsm_lab.sym} 1200 155 0 0 {name=l66
lab=ph1d_b}
C {dsm_lab.sym} 1200 185 0 0 {name=l67
lab=ph2}
C {dsm_lab.sym} 1200 215 0 0 {name=l68
lab=ph2_b}
C {dsm_lab.sym} 1200 245 0 0 {name=l69
lab=ph2d}
C {dsm_lab.sym} 1200 275 0 0 {name=l70
lab=ph2d_b}
C {dsm_lab.sym} 1200 305 0 0 {name=l71
lab=dacp}
C {dsm_lab.sym} 1200 335 0 0 {name=l72
lab=dacp_b}
C {dsm_lab.sym} 1200 365 0 0 {name=l73
lab=dacn}
C {dsm_lab.sym} 1200 395 0 0 {name=l74
lab=dacn_b}
C {dsm_lab.sym} 1200 425 0 0 {name=l75
lab=rst}
C {dsm_lab.sym} 1200 455 0 0 {name=l76
lab=rst_b}
C {dsm_lab.sym} 1380 65 0 1 {name=l77
lab=ph1}
C {dsm_lab.sym} 1500 -65 0 0 {name=l78
lab=vdd}
C {dsm_lab_b.sym} 1500 135 0 0 {name=l79
lab=vss}
C {dsm_lab.sym} 1440 290 0 1 {name=l80
lab=ph2d}
C {dsm_lab.sym} 1440 310 0 1 {name=l81
lab=q}
C {dsm_lab.sym} 1500 250 0 0 {name=l82
lab=vdd}
C {dsm_lab_b.sym} 1500 350 0 0 {name=l83
lab=vss}
C {dsm_lab.sym} 1710 300 0 0 {name=l84
lab=dacp}
C {dsm_lab.sym} 1650 250 0 0 {name=l85
lab=vdd}
C {dsm_lab_b.sym} 1650 350 0 0 {name=l86
lab=vss}
C {dsm_lab.sym} 1440 450 0 1 {name=l87
lab=ph2d}
C {dsm_lab.sym} 1440 470 0 1 {name=l88
lab=qb}
C {dsm_lab.sym} 1500 410 0 0 {name=l89
lab=vdd}
C {dsm_lab_b.sym} 1500 510 0 0 {name=l90
lab=vss}
C {dsm_lab.sym} 1710 460 0 0 {name=l91
lab=dacn}
C {dsm_lab.sym} 1650 410 0 0 {name=l92
lab=vdd}
C {dsm_lab_b.sym} 1650 510 0 0 {name=l93
lab=vss}
C {dsm_lab.sym} 1720 655 0 0 {name=l94
lab=ph1}
C {dsm_lab.sym} 1720 685 0 0 {name=l95
lab=ph1_b}
C {dsm_lab.sym} 1720 715 0 0 {name=l96
lab=ph1d}
C {dsm_lab.sym} 1720 745 0 0 {name=l97
lab=ph1d_b}
C {dsm_lab.sym} 1720 775 0 0 {name=l98
lab=ph2}
C {dsm_lab.sym} 1720 805 0 0 {name=l99
lab=ph2_b}
C {dsm_lab.sym} 1720 835 0 0 {name=l100
lab=ph2d}
C {dsm_lab.sym} 1720 865 0 0 {name=l101
lab=ph2d_b}
C {dsm_lab.sym} 1600 585 0 0 {name=l102
lab=vdd}
C {dsm_lab_b.sym} 1600 935 0 0 {name=l103
lab=vss}
