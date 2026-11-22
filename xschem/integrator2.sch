v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {integrator2: SC integrator, bottom-plate sampling, separate DAC cap, SC CMFB} -580 -680 0 0 0.36 0.36 {}
T {Cs = 0.1p, Cdac = Cs/2 = 0.05p on the 2 V VREFP/VREFN spread, Ci = 0.2p; CMFB Cc = 0.05p, Cs_cm = 0.025p (across Cc in ph2, refreshed to VCM - vbn0 in ph1).} -580 -645 0 0 0.22 0.22 {}
T {phi1: Cs samples the input, Cdac is emptied to VCM.  phi2: Cs dumps to VCM and Cdac switches to VREFP/VREFN (dacp/dacn = phi2d AND q/qb),} -580 -620 0 0 0.22 0.22 {}
T {so x = outp - outn steps by (Cs*u - Cdac*v*2V)/Ci. Summing-node switches use phi1/phi2, input-side switches phi1d/phi2d (bottom-plate sampling).} -580 -598 0 0 0.22 0.22 {}
N 20 0 19 0 {}
N 20 0 60 0 {}
N 140 0 190 0 {}
N 190 0 240 0 {}
N 190 0 190 150 {}
N 270 150 290 150 {}
N 190 0 190 -1 {}
N 300 0 360 0 {}
N 360 0 380 0 {}
N 380 0 460 0 {}
N 460 0 560 0 {}
N 460 0 460 150 {}
N 540 150 560 150 {}
N 360 0 360 1 {}
N 380 -90 380 -190 {}
N 380 0 380 -30 {}
N 280 -190 330 -190 {}
N 200 -190 180 -190 {}
N 280 -340 330 -340 {}
N 200 -340 180 -340 {}
N 280 -490 330 -490 {}
N 200 -490 180 -490 {}
N 330 -190 330 -340 {}
N 330 -340 330 -490 {}
N 330 -190 380 -190 {}
N 380 -190 381 -190 {}
N 640 0 720 0 {}
N 720 0 800 0 {}
N 800 0 800 240 {}
N 800 240 900 240 {}
N 720 0 720 -1 {}
N 720 -1 720 -150 {}
N 720 -150 970 -150 {}
N 720 -150 720 -280 {}
N 720 -280 960 -280 {}
N 1030 -150 1160 -150 {}
N 1160 -150 1160 240 {}
N 1040 -280 1160 -280 {}
N 1160 -280 1160 -150 {}
N 20 520 19 520 {}
N 20 520 60 520 {}
N 140 520 190 520 {}
N 190 520 240 520 {}
N 190 520 190 370 {}
N 270 370 290 370 {}
N 190 520 190 521 {}
N 300 520 360 520 {}
N 360 520 380 520 {}
N 380 520 460 520 {}
N 460 520 560 520 {}
N 460 520 460 370 {}
N 540 370 560 370 {}
N 360 520 360 519 {}
N 380 610 380 710 {}
N 380 520 380 550 {}
N 280 710 330 710 {}
N 200 710 180 710 {}
N 280 860 330 860 {}
N 200 860 180 860 {}
N 280 1010 330 1010 {}
N 200 1010 180 1010 {}
N 330 710 330 860 {}
N 330 860 330 1010 {}
N 330 710 380 710 {}
N 380 710 381 710 {}
N 640 520 720 520 {}
N 720 520 800 520 {}
N 800 520 800 280 {}
N 800 280 900 280 {}
N 720 520 720 521 {}
N 720 521 720 670 {}
N 720 670 970 670 {}
N 720 670 720 800 {}
N 720 800 960 800 {}
N 1030 670 1160 670 {}
N 1160 670 1160 280 {}
N 1040 800 1160 800 {}
N 1160 800 1160 670 {}
N 1100 240 1160 240 {}
N 1160 240 1380 240 {}
N 1380 240 1420 240 {}
N 1100 280 1160 280 {}
N 1160 280 1300 280 {}
N 1300 280 1420 280 {}
N 1420 240 1460 240 {}
N 1420 280 1460 280 {}
N 1030 180 1030 120 {}
N 1030 120 1250 120 {}
N 1250 120 1380 120 {}
N 1250 120 1250 119 {}
N 1380 140 1380 120 {}
N 1380 200 1380 240 {}
N 1300 320 1300 280 {}
N 1300 380 1300 400 {}
N 1580 -150 1560 -150 {}
N 1820 -150 1840 -150 {}
N 1580 20 1560 20 {}
N 1820 20 1840 20 {}
N 1660 -150 1700 -150 {}
N 1700 -150 1740 -150 {}
N 1660 20 1700 20 {}
N 1700 20 1740 20 {}
N 1700 -150 1700 -95 {}
N 1700 -35 1700 20 {}
N 1700 -150 1700 -151 {}
N 1700 20 1700 21 {}
N 1580 450 1560 450 {}
N 1820 450 1840 450 {}
N 1580 620 1560 620 {}
N 1820 620 1840 620 {}
N 1660 450 1700 450 {}
N 1700 450 1740 450 {}
N 1660 620 1700 620 {}
N 1700 620 1740 620 {}
N 1700 450 1700 505 {}
N 1700 565 1700 620 {}
N 1700 450 1700 449 {}
N 1700 620 1700 621 {}
N -560 -560 -559 -560 {}
N -561 -560 -560 -560 {}
N -560 -526 -559 -526 {}
N -561 -526 -560 -526 {}
N -560 -492 -559 -492 {}
N -561 -492 -560 -492 {}
N -560 -458 -559 -458 {}
N -561 -458 -560 -458 {}
N -560 -424 -559 -424 {}
N -561 -424 -560 -424 {}
N -560 -390 -559 -390 {}
N -561 -390 -560 -390 {}
N -560 -356 -559 -356 {}
N -561 -356 -560 -356 {}
N -560 -322 -559 -322 {}
N -561 -322 -560 -322 {}
N -560 -288 -559 -288 {}
N -561 -288 -560 -288 {}
N -560 -254 -559 -254 {}
N -561 -254 -560 -254 {}
N -560 -220 -559 -220 {}
N -561 -220 -560 -220 {}
N -560 -186 -559 -186 {}
N -561 -186 -560 -186 {}
N -410 -560 -409 -560 {}
N -411 -560 -410 -560 {}
N -410 -526 -409 -526 {}
N -411 -526 -410 -526 {}
N -410 -492 -409 -492 {}
N -411 -492 -410 -492 {}
N -410 -458 -409 -458 {}
N -411 -458 -410 -458 {}
N -410 -424 -409 -424 {}
N -411 -424 -410 -424 {}
N -410 -390 -409 -390 {}
N -411 -390 -410 -390 {}
N -410 -356 -409 -356 {}
N -411 -356 -410 -356 {}
N -410 -322 -409 -322 {}
N -411 -322 -410 -322 {}
N -410 -288 -409 -288 {}
N -411 -288 -410 -288 {}
N -410 -254 -409 -254 {}
N -411 -254 -410 -254 {}
N -410 -220 -409 -220 {}
N -411 -220 -410 -220 {}
N -410 -186 -409 -186 {}
N -411 -186 -410 -186 {}
N 100 -40 100 -60 {}
N 100 40 100 60 {}
N 70 -40 70 -60 {}
N 70 40 70 60 {}
N 230 110 230 90 {}
N 230 190 230 210 {}
N 200 110 200 90 {}
N 200 190 200 210 {}
N 500 110 500 90 {}
N 500 190 500 210 {}
N 470 110 470 90 {}
N 470 190 470 210 {}
N 600 -40 600 -60 {}
N 600 40 600 60 {}
N 570 -40 570 -60 {}
N 570 40 570 60 {}
N 240 -230 240 -250 {}
N 240 -150 240 -130 {}
N 210 -230 210 -250 {}
N 210 -150 210 -130 {}
N 240 -380 240 -400 {}
N 240 -300 240 -280 {}
N 210 -380 210 -400 {}
N 210 -300 210 -280 {}
N 240 -530 240 -550 {}
N 240 -450 240 -430 {}
N 210 -530 210 -550 {}
N 210 -450 210 -430 {}
N 1000 -320 1000 -340 {}
N 1000 -240 1000 -220 {}
N 970 -320 970 -340 {}
N 970 -240 970 -220 {}
N 100 480 100 460 {}
N 100 560 100 580 {}
N 70 480 70 460 {}
N 70 560 70 580 {}
N 230 330 230 310 {}
N 230 410 230 430 {}
N 200 330 200 310 {}
N 200 410 200 430 {}
N 500 330 500 310 {}
N 500 410 500 430 {}
N 470 330 470 310 {}
N 470 410 470 430 {}
N 600 480 600 460 {}
N 600 560 600 580 {}
N 570 480 570 460 {}
N 570 560 570 580 {}
N 240 670 240 650 {}
N 240 750 240 770 {}
N 210 670 210 650 {}
N 210 750 210 770 {}
N 240 820 240 800 {}
N 240 900 240 920 {}
N 210 820 210 800 {}
N 210 900 210 920 {}
N 240 970 240 950 {}
N 240 1050 240 1070 {}
N 210 970 210 950 {}
N 210 1050 210 1070 {}
N 1000 760 1000 740 {}
N 1000 840 1000 860 {}
N 970 760 970 740 {}
N 970 840 970 860 {}
N 940 340 940 360 {}
N 980 340 980 360 {}
N 1020 340 1020 360 {}
N 1060 340 1060 360 {}
N 970 180 970 160 {}
N 1100 320 1120 320 {}
N 1620 -190 1620 -210 {}
N 1620 -110 1620 -90 {}
N 1590 -190 1590 -210 {}
N 1590 -110 1590 -90 {}
N 1780 -190 1780 -210 {}
N 1780 -110 1780 -90 {}
N 1750 -190 1750 -210 {}
N 1750 -110 1750 -90 {}
N 1620 -20 1620 -40 {}
N 1620 60 1620 80 {}
N 1590 -20 1590 -40 {}
N 1590 60 1590 80 {}
N 1780 -20 1780 -40 {}
N 1780 60 1780 80 {}
N 1750 -20 1750 -40 {}
N 1750 60 1750 80 {}
N 1620 410 1620 390 {}
N 1620 490 1620 510 {}
N 1590 410 1590 390 {}
N 1590 490 1590 510 {}
N 1780 410 1780 390 {}
N 1780 490 1780 510 {}
N 1750 410 1750 390 {}
N 1750 490 1750 510 {}
N 1620 580 1620 560 {}
N 1620 660 1620 680 {}
N 1590 580 1590 560 {}
N 1590 660 1590 680 {}
N 1780 580 1780 560 {}
N 1780 660 1780 680 {}
N 1750 580 1750 560 {}
N 1750 660 1750 680 {}
C {tg_2u.sym} 100 0 0 0 {name=XS1P}
C {dsm_cap.sym} 270 0 1 0 {name=CSP
value=0.1p}
C {tg_2u.sym} 230 150 0 0 {name=XS2P}
C {tg_2u.sym} 500 150 0 0 {name=XS6P}
C {tg_2u.sym} 600 0 0 0 {name=XS7P}
C {dsm_cap.sym} 380 -60 0 0 {name=CDP
value=0.05p}
C {tg_1u.sym} 240 -190 0 0 {name=XS3P}
C {tg_1u.sym} 240 -340 0 0 {name=XS4P}
C {tg_1u.sym} 240 -490 0 0 {name=XS5P}
C {dsm_cap.sym} 1000 -150 1 0 {name=CIP
value=0.2p}
C {tg_1u.sym} 1000 -280 0 0 {name=XRP}
C {tg_2u.sym} 100 520 0 0 {name=XS1N}
C {dsm_cap.sym} 270 520 1 0 {name=CSN
value=0.1p}
C {tg_2u.sym} 230 370 0 0 {name=XS2N}
C {tg_2u.sym} 500 370 0 0 {name=XS6N}
C {tg_2u.sym} 600 520 0 0 {name=XS7N}
C {dsm_cap.sym} 380 580 0 0 {name=CDN
value=0.05p}
C {tg_1u.sym} 240 710 0 0 {name=XS3N}
C {tg_1u.sym} 240 860 0 0 {name=XS4N}
C {tg_1u.sym} 240 1010 0 0 {name=XS5N}
C {dsm_cap.sym} 1000 670 1 0 {name=CIN
value=0.2p}
C {tg_1u.sym} 1000 800 0 0 {name=XRN}
C {ota2.sym} 1000 260 0 0 {name=XOTA}
C {dsm_cap.sym} 1380 170 0 0 {name=CCP
value=0.05p}
C {dsm_cap.sym} 1300 350 0 0 {name=CCN
value=0.05p}
C {tg_05u.sym} 1620 -150 0 0 {name=XM1P}
C {tg_05u.sym} 1780 -150 0 0 {name=XM3P}
C {tg_05u.sym} 1620 20 0 0 {name=XM2P}
C {tg_05u.sym} 1780 20 0 0 {name=XM4P}
C {dsm_cap.sym} 1700 -65 0 0 {name=CMP
value=0.025p}
C {tg_05u.sym} 1620 450 0 0 {name=XM1N}
C {tg_05u.sym} 1780 450 0 0 {name=XM3N}
C {tg_05u.sym} 1620 620 0 0 {name=XM2N}
C {tg_05u.sym} 1780 620 0 0 {name=XM4N}
C {dsm_cap.sym} 1700 535 0 0 {name=CMN
value=0.025p}
C {dsm_ipin.sym} 19 0 0 1 {name=p1
lab=inp}
C {dsm_lab.sym} 290 150 0 0 {name=l2
lab=vcm}
C {dsm_lab.sym} 190 -1 0 0 {name=l3
lab=tp}
C {dsm_lab.sym} 560 150 0 0 {name=l4
lab=vcm}
C {dsm_lab_b.sym} 360 1 0 0 {name=l5
lab=bp}
C {dsm_lab.sym} 180 -190 0 1 {name=l6
lab=vcm}
C {dsm_lab.sym} 180 -340 0 1 {name=l7
lab=vrefp}
C {dsm_lab.sym} 180 -490 0 1 {name=l8
lab=vrefn}
C {dsm_lab.sym} 381 -190 0 0 {name=l9
lab=dp}
C {dsm_lab.sym} 720 -1 0 0 {name=l10
lab=sp}
C {dsm_ipin.sym} 19 520 0 1 {name=p11
lab=inn}
C {dsm_lab.sym} 290 370 0 0 {name=l12
lab=vcm}
C {dsm_lab_b.sym} 190 521 0 0 {name=l13
lab=tn}
C {dsm_lab.sym} 560 370 0 0 {name=l14
lab=vcm}
C {dsm_lab.sym} 360 519 0 0 {name=l15
lab=bn}
C {dsm_lab.sym} 180 710 0 1 {name=l16
lab=vcm}
C {dsm_lab.sym} 180 860 0 1 {name=l17
lab=vrefn}
C {dsm_lab.sym} 180 1010 0 1 {name=l18
lab=vrefp}
C {dsm_lab.sym} 381 710 0 0 {name=l19
lab=dn}
C {dsm_lab_b.sym} 720 521 0 0 {name=l20
lab=sn}
C {dsm_opin.sym} 1460 240 0 0 {name=p21
lab=outp}
C {dsm_opin.sym} 1460 280 0 0 {name=p22
lab=outn}
C {dsm_lab.sym} 1250 119 0 0 {name=l23
lab=vbn}
C {dsm_lab_b.sym} 1300 400 0 0 {name=l24
lab=vbn}
C {dsm_lab.sym} 1560 -150 0 1 {name=l25
lab=outp}
C {dsm_lab.sym} 1840 -150 0 0 {name=l26
lab=vcm}
C {dsm_lab.sym} 1560 20 0 1 {name=l27
lab=vbn}
C {dsm_lab.sym} 1840 20 0 0 {name=l28
lab=vbn0}
C {dsm_lab.sym} 1700 -151 0 0 {name=l29
lab=mpt}
C {dsm_lab_b.sym} 1700 21 0 0 {name=l30
lab=mpb}
C {dsm_lab.sym} 1560 450 0 1 {name=l31
lab=outn}
C {dsm_lab.sym} 1840 450 0 0 {name=l32
lab=vcm}
C {dsm_lab.sym} 1560 620 0 1 {name=l33
lab=vbn}
C {dsm_lab.sym} 1840 620 0 0 {name=l34
lab=vbn0}
C {dsm_lab.sym} 1700 449 0 0 {name=l35
lab=mnt}
C {dsm_lab_b.sym} 1700 621 0 0 {name=l36
lab=mnb}
C {dsm_iopin.sym} -559 -560 0 0 {name=p37
lab=vrefp}
C {dsm_iopin.sym} -559 -526 0 0 {name=p38
lab=vrefn}
C {dsm_iopin.sym} -559 -492 0 0 {name=p39
lab=vcm}
C {dsm_iopin.sym} -559 -458 0 0 {name=p40
lab=vbn0}
C {dsm_iopin.sym} -559 -424 0 0 {name=p41
lab=vbt}
C {dsm_iopin.sym} -559 -390 0 0 {name=p42
lab=vbp}
C {dsm_iopin.sym} -559 -356 0 0 {name=p43
lab=vcp}
C {dsm_iopin.sym} -559 -322 0 0 {name=p44
lab=vcn}
C {dsm_iopin.sym} -559 -288 0 0 {name=p45
lab=vdd}
C {dsm_iopin.sym} -559 -254 0 0 {name=p46
lab=vss}
C {dsm_iopin.sym} -559 -220 0 0 {name=p47
lab=ph1}
C {dsm_iopin.sym} -559 -186 0 0 {name=p48
lab=ph1_b}
C {dsm_iopin.sym} -409 -560 0 0 {name=p49
lab=ph1d}
C {dsm_iopin.sym} -409 -526 0 0 {name=p50
lab=ph1d_b}
C {dsm_iopin.sym} -409 -492 0 0 {name=p51
lab=ph2}
C {dsm_iopin.sym} -409 -458 0 0 {name=p52
lab=ph2_b}
C {dsm_iopin.sym} -409 -424 0 0 {name=p53
lab=ph2d}
C {dsm_iopin.sym} -409 -390 0 0 {name=p54
lab=ph2d_b}
C {dsm_iopin.sym} -409 -356 0 0 {name=p55
lab=dacp}
C {dsm_iopin.sym} -409 -322 0 0 {name=p56
lab=dacp_b}
C {dsm_iopin.sym} -409 -288 0 0 {name=p57
lab=dacn}
C {dsm_iopin.sym} -409 -254 0 0 {name=p58
lab=dacn_b}
C {dsm_iopin.sym} -409 -220 0 0 {name=p59
lab=rst}
C {dsm_iopin.sym} -409 -186 0 0 {name=p60
lab=rst_b}
C {dsm_lab.sym} 100 -60 0 0 {name=l61
lab=ph1d}
C {dsm_lab_b.sym} 100 60 0 0 {name=l62
lab=ph1d_b}
C {dsm_lab.sym} 70 -60 0 0 {name=l63
lab=vdd}
C {dsm_lab_b.sym} 70 60 0 0 {name=l64
lab=vss}
C {dsm_lab.sym} 230 90 0 0 {name=l65
lab=ph2d}
C {dsm_lab_b.sym} 230 210 0 0 {name=l66
lab=ph2d_b}
C {dsm_lab.sym} 200 90 0 0 {name=l67
lab=vdd}
C {dsm_lab_b.sym} 200 210 0 0 {name=l68
lab=vss}
C {dsm_lab.sym} 500 90 0 0 {name=l69
lab=ph1}
C {dsm_lab_b.sym} 500 210 0 0 {name=l70
lab=ph1_b}
C {dsm_lab.sym} 470 90 0 0 {name=l71
lab=vdd}
C {dsm_lab_b.sym} 470 210 0 0 {name=l72
lab=vss}
C {dsm_lab.sym} 600 -60 0 0 {name=l73
lab=ph2}
C {dsm_lab_b.sym} 600 60 0 0 {name=l74
lab=ph2_b}
C {dsm_lab.sym} 570 -60 0 0 {name=l75
lab=vdd}
C {dsm_lab_b.sym} 570 60 0 0 {name=l76
lab=vss}
C {dsm_lab.sym} 240 -250 0 0 {name=l77
lab=ph1d}
C {dsm_lab_b.sym} 240 -130 0 0 {name=l78
lab=ph1d_b}
C {dsm_lab.sym} 210 -250 0 0 {name=l79
lab=vdd}
C {dsm_lab_b.sym} 210 -130 0 0 {name=l80
lab=vss}
C {dsm_lab.sym} 240 -400 0 0 {name=l81
lab=dacp}
C {dsm_lab_b.sym} 240 -280 0 0 {name=l82
lab=dacp_b}
C {dsm_lab.sym} 210 -400 0 0 {name=l83
lab=vdd}
C {dsm_lab_b.sym} 210 -280 0 0 {name=l84
lab=vss}
C {dsm_lab.sym} 240 -550 0 0 {name=l85
lab=dacn}
C {dsm_lab_b.sym} 240 -430 0 0 {name=l86
lab=dacn_b}
C {dsm_lab.sym} 210 -550 0 0 {name=l87
lab=vdd}
C {dsm_lab_b.sym} 210 -430 0 0 {name=l88
lab=vss}
C {dsm_lab.sym} 1000 -340 0 0 {name=l89
lab=rst}
C {dsm_lab_b.sym} 1000 -220 0 0 {name=l90
lab=rst_b}
C {dsm_lab.sym} 970 -340 0 0 {name=l91
lab=vdd}
C {dsm_lab_b.sym} 970 -220 0 0 {name=l92
lab=vss}
C {dsm_lab.sym} 100 460 0 0 {name=l93
lab=ph1d}
C {dsm_lab_b.sym} 100 580 0 0 {name=l94
lab=ph1d_b}
C {dsm_lab.sym} 70 460 0 0 {name=l95
lab=vdd}
C {dsm_lab_b.sym} 70 580 0 0 {name=l96
lab=vss}
C {dsm_lab.sym} 230 310 0 0 {name=l97
lab=ph2d}
C {dsm_lab_b.sym} 230 430 0 0 {name=l98
lab=ph2d_b}
C {dsm_lab.sym} 200 310 0 0 {name=l99
lab=vdd}
C {dsm_lab_b.sym} 200 430 0 0 {name=l100
lab=vss}
C {dsm_lab.sym} 500 310 0 0 {name=l101
lab=ph1}
C {dsm_lab_b.sym} 500 430 0 0 {name=l102
lab=ph1_b}
C {dsm_lab.sym} 470 310 0 0 {name=l103
lab=vdd}
C {dsm_lab_b.sym} 470 430 0 0 {name=l104
lab=vss}
C {dsm_lab.sym} 600 460 0 0 {name=l105
lab=ph2}
C {dsm_lab_b.sym} 600 580 0 0 {name=l106
lab=ph2_b}
C {dsm_lab.sym} 570 460 0 0 {name=l107
lab=vdd}
C {dsm_lab_b.sym} 570 580 0 0 {name=l108
lab=vss}
C {dsm_lab.sym} 240 650 0 0 {name=l109
lab=ph1d}
C {dsm_lab_b.sym} 240 770 0 0 {name=l110
lab=ph1d_b}
C {dsm_lab.sym} 210 650 0 0 {name=l111
lab=vdd}
C {dsm_lab_b.sym} 210 770 0 0 {name=l112
lab=vss}
C {dsm_lab.sym} 240 800 0 0 {name=l113
lab=dacp}
C {dsm_lab_b.sym} 240 920 0 0 {name=l114
lab=dacp_b}
C {dsm_lab.sym} 210 800 0 0 {name=l115
lab=vdd}
C {dsm_lab_b.sym} 210 920 0 0 {name=l116
lab=vss}
C {dsm_lab.sym} 240 950 0 0 {name=l117
lab=dacn}
C {dsm_lab_b.sym} 240 1070 0 0 {name=l118
lab=dacn_b}
C {dsm_lab.sym} 210 950 0 0 {name=l119
lab=vdd}
C {dsm_lab_b.sym} 210 1070 0 0 {name=l120
lab=vss}
C {dsm_lab.sym} 1000 740 0 0 {name=l121
lab=rst}
C {dsm_lab_b.sym} 1000 860 0 0 {name=l122
lab=rst_b}
C {dsm_lab.sym} 970 740 0 0 {name=l123
lab=vdd}
C {dsm_lab_b.sym} 970 860 0 0 {name=l124
lab=vss}
C {dsm_lab_b.sym} 940 360 0 0 {name=l125
lab=vbt}
C {dsm_lab_b.sym} 980 360 0 0 {name=l126
lab=vbp}
C {dsm_lab_b.sym} 1020 360 0 0 {name=l127
lab=vcp}
C {dsm_lab_b.sym} 1060 360 0 0 {name=l128
lab=vcn}
C {dsm_lab.sym} 970 160 0 0 {name=l129
lab=vdd}
C {dsm_lab.sym} 1120 320 0 0 {name=l130
lab=vss}
C {dsm_lab.sym} 1620 -210 0 0 {name=l131
lab=ph2}
C {dsm_lab_b.sym} 1620 -90 0 0 {name=l132
lab=ph2_b}
C {dsm_lab.sym} 1590 -210 0 0 {name=l133
lab=vdd}
C {dsm_lab_b.sym} 1590 -90 0 0 {name=l134
lab=vss}
C {dsm_lab.sym} 1780 -210 0 0 {name=l135
lab=ph1}
C {dsm_lab_b.sym} 1780 -90 0 0 {name=l136
lab=ph1_b}
C {dsm_lab.sym} 1750 -210 0 0 {name=l137
lab=vdd}
C {dsm_lab_b.sym} 1750 -90 0 0 {name=l138
lab=vss}
C {dsm_lab.sym} 1620 -40 0 0 {name=l139
lab=ph2}
C {dsm_lab_b.sym} 1620 80 0 0 {name=l140
lab=ph2_b}
C {dsm_lab.sym} 1590 -40 0 0 {name=l141
lab=vdd}
C {dsm_lab_b.sym} 1590 80 0 0 {name=l142
lab=vss}
C {dsm_lab.sym} 1780 -40 0 0 {name=l143
lab=ph1}
C {dsm_lab_b.sym} 1780 80 0 0 {name=l144
lab=ph1_b}
C {dsm_lab.sym} 1750 -40 0 0 {name=l145
lab=vdd}
C {dsm_lab_b.sym} 1750 80 0 0 {name=l146
lab=vss}
C {dsm_lab.sym} 1620 390 0 0 {name=l147
lab=ph2}
C {dsm_lab_b.sym} 1620 510 0 0 {name=l148
lab=ph2_b}
C {dsm_lab.sym} 1590 390 0 0 {name=l149
lab=vdd}
C {dsm_lab_b.sym} 1590 510 0 0 {name=l150
lab=vss}
C {dsm_lab.sym} 1780 390 0 0 {name=l151
lab=ph1}
C {dsm_lab_b.sym} 1780 510 0 0 {name=l152
lab=ph1_b}
C {dsm_lab.sym} 1750 390 0 0 {name=l153
lab=vdd}
C {dsm_lab_b.sym} 1750 510 0 0 {name=l154
lab=vss}
C {dsm_lab.sym} 1620 560 0 0 {name=l155
lab=ph2}
C {dsm_lab_b.sym} 1620 680 0 0 {name=l156
lab=ph2_b}
C {dsm_lab.sym} 1590 560 0 0 {name=l157
lab=vdd}
C {dsm_lab_b.sym} 1590 680 0 0 {name=l158
lab=vss}
C {dsm_lab.sym} 1780 560 0 0 {name=l159
lab=ph1}
C {dsm_lab_b.sym} 1780 680 0 0 {name=l160
lab=ph1_b}
C {dsm_lab.sym} 1750 560 0 0 {name=l161
lab=vdd}
C {dsm_lab_b.sym} 1750 680 0 0 {name=l162
lab=vss}
