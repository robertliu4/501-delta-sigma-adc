v {xschem version=3.4.5 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {clkgen: non-overlapping two-phase clock from standard cells (gf180mcu_fd_sc_mcu7t5v0)} -220 -180 0 0 0.34 0.34 {}
T {phi1 is high while clk is low. n1 = NOR(clk, phi2d): phi1 rises only after phi2d has fallen. 3 x dlyd_1 to the early tap (phi), 2 more to the late tap (phi_d).} -220 -145 0 0 0.22 0.22 {}
T {Non-overlap >= 2.9 ns and bottom-plate advance >= 2.4 ns at every corner (sim/results/clockgen.txt).} -220 -120 0 0 0.22 0.22 {}
N -40 320 -100 320 {}
N 160 0 220 0 {}
N 300 0 350 0 {}
N 430 0 480 0 {}
N 560 0 650 0 {}
N 650 0 670 0 {}
N 750 0 800 0 {}
N 880 0 920 0 {}
N 650 0 650 130 {}
N 650 130 650 270 {}
N 650 270 690 270 {}
N 650 130 690 130 {}
N 920 0 960 0 {}
N 920 0 920 140 {}
N 920 140 960 140 {}
N 770 130 810 130 {}
N 770 270 810 270 {}
N 1040 0 1080 0 {}
N 1040 140 1080 140 {}
N 650 0 650 -1 {}
N 920 0 920 -1 {}
N 160 0 160 1 {}
N 160 640 220 640 {}
N 300 640 350 640 {}
N 430 640 480 640 {}
N 560 640 650 640 {}
N 650 640 670 640 {}
N 750 640 800 640 {}
N 880 640 920 640 {}
N 650 640 650 770 {}
N 650 770 650 910 {}
N 650 910 690 910 {}
N 650 770 690 770 {}
N 920 640 960 640 {}
N 920 640 920 780 {}
N 920 780 960 780 {}
N 770 770 810 770 {}
N 770 910 810 910 {}
N 1040 640 1080 640 {}
N 1040 780 1080 780 {}
N 650 640 650 639 {}
N 920 640 920 639 {}
N 160 640 160 641 {}
N 40 320 70 320 {}
N -200 520 -199 520 {}
N -200 560 -199 560 {}
N -201 520 -200 520 {}
N -201 560 -200 560 {}
N 0 290 0 270 {}
N 0 350 0 370 {}
N 80 -10 60 -10 {}
N 80 10 60 10 {}
N 120 -30 120 -50 {}
N 120 30 120 50 {}
N 260 -30 260 -50 {}
N 260 30 260 50 {}
N 390 -30 390 -50 {}
N 390 30 390 50 {}
N 520 -30 520 -50 {}
N 520 30 520 50 {}
N 710 -30 710 -50 {}
N 710 30 710 50 {}
N 840 -30 840 -50 {}
N 840 30 840 50 {}
N 730 100 730 80 {}
N 730 160 730 180 {}
N 730 240 730 220 {}
N 730 300 730 320 {}
N 1000 -30 1000 -50 {}
N 1000 30 1000 50 {}
N 1000 110 1000 90 {}
N 1000 170 1000 190 {}
N 80 630 60 630 {}
N 80 650 60 650 {}
N 120 610 120 590 {}
N 120 670 120 690 {}
N 260 610 260 590 {}
N 260 670 260 690 {}
N 390 610 390 590 {}
N 390 670 390 690 {}
N 520 610 520 590 {}
N 520 670 520 690 {}
N 710 610 710 590 {}
N 710 670 710 690 {}
N 840 610 840 590 {}
N 840 670 840 690 {}
N 730 740 730 720 {}
N 730 800 730 820 {}
N 730 880 730 860 {}
N 730 940 730 960 {}
N 1000 610 1000 590 {}
N 1000 670 1000 690 {}
N 1000 750 1000 730 {}
N 1000 810 1000 830 {}
C {gf180mcu_fd_sc_mcu7t5v0__inv_2.sym} 0 320 0 0 {name=XI0}
C {gf180mcu_fd_sc_mcu7t5v0__nor2_1.sym} 120 0 0 0 {name=XN1}
C {gf180mcu_fd_sc_mcu7t5v0__dlyd_1.sym} 260 0 0 0 {name=XD1a0}
C {gf180mcu_fd_sc_mcu7t5v0__dlyd_1.sym} 390 0 0 0 {name=XD1a1}
C {gf180mcu_fd_sc_mcu7t5v0__dlyd_1.sym} 520 0 0 0 {name=XD1a2}
C {gf180mcu_fd_sc_mcu7t5v0__dlyd_1.sym} 710 0 0 0 {name=XD1b0}
C {gf180mcu_fd_sc_mcu7t5v0__dlyd_1.sym} 840 0 0 0 {name=XD1b1}
C {gf180mcu_fd_sc_mcu7t5v0__buf_4.sym} 730 130 0 0 {name=XB1a}
C {gf180mcu_fd_sc_mcu7t5v0__inv_4.sym} 730 270 0 0 {name=XV1a}
C {gf180mcu_fd_sc_mcu7t5v0__buf_4.sym} 1000 0 0 0 {name=XB1b}
C {gf180mcu_fd_sc_mcu7t5v0__inv_4.sym} 1000 140 0 0 {name=XV1b}
C {gf180mcu_fd_sc_mcu7t5v0__nor2_1.sym} 120 640 0 0 {name=XN2}
C {gf180mcu_fd_sc_mcu7t5v0__dlyd_1.sym} 260 640 0 0 {name=XD2a0}
C {gf180mcu_fd_sc_mcu7t5v0__dlyd_1.sym} 390 640 0 0 {name=XD2a1}
C {gf180mcu_fd_sc_mcu7t5v0__dlyd_1.sym} 520 640 0 0 {name=XD2a2}
C {gf180mcu_fd_sc_mcu7t5v0__dlyd_1.sym} 710 640 0 0 {name=XD2b0}
C {gf180mcu_fd_sc_mcu7t5v0__dlyd_1.sym} 840 640 0 0 {name=XD2b1}
C {gf180mcu_fd_sc_mcu7t5v0__buf_4.sym} 730 770 0 0 {name=XB2a}
C {gf180mcu_fd_sc_mcu7t5v0__inv_4.sym} 730 910 0 0 {name=XV2a}
C {gf180mcu_fd_sc_mcu7t5v0__buf_4.sym} 1000 640 0 0 {name=XB2b}
C {gf180mcu_fd_sc_mcu7t5v0__inv_4.sym} 1000 780 0 0 {name=XV2b}
C {dsm_ipin.sym} -100 320 0 1 {name=p1
lab=clk}
C {dsm_opin.sym} 810 130 0 0 {name=p2
lab=ph1}
C {dsm_opin.sym} 810 270 0 0 {name=p3
lab=ph1_b}
C {dsm_opin.sym} 1080 0 0 0 {name=p4
lab=ph1d}
C {dsm_opin.sym} 1080 140 0 0 {name=p5
lab=ph1d_b}
C {dsm_lab.sym} 650 -1 0 0 {name=l6
lab=a1}
C {dsm_lab.sym} 920 -1 0 0 {name=l7
lab=b1}
C {dsm_lab_b.sym} 160 1 0 0 {name=l8
lab=n1}
C {dsm_opin.sym} 810 770 0 0 {name=p9
lab=ph2}
C {dsm_opin.sym} 810 910 0 0 {name=p10
lab=ph2_b}
C {dsm_opin.sym} 1080 640 0 0 {name=p11
lab=ph2d}
C {dsm_opin.sym} 1080 780 0 0 {name=p12
lab=ph2d_b}
C {dsm_lab.sym} 650 639 0 0 {name=l13
lab=a2}
C {dsm_lab.sym} 920 639 0 0 {name=l14
lab=b2}
C {dsm_lab_b.sym} 160 641 0 0 {name=l15
lab=n2}
C {dsm_lab.sym} 70 320 0 0 {name=l16
lab=clkb}
C {dsm_iopin.sym} -199 520 0 0 {name=p17
lab=vdd}
C {dsm_iopin.sym} -199 560 0 0 {name=p18
lab=vss}
C {dsm_lab.sym} 0 270 0 0 {name=l19
lab=vdd}
C {dsm_lab_b.sym} 0 370 0 0 {name=l20
lab=vss}
C {dsm_lab.sym} 60 -10 0 1 {name=l21
lab=clk}
C {dsm_lab.sym} 60 10 0 1 {name=l22
lab=ph2d}
C {dsm_lab.sym} 120 -50 0 0 {name=l23
lab=vdd}
C {dsm_lab_b.sym} 120 50 0 0 {name=l24
lab=vss}
C {dsm_lab.sym} 260 -50 0 0 {name=l25
lab=vdd}
C {dsm_lab_b.sym} 260 50 0 0 {name=l26
lab=vss}
C {dsm_lab.sym} 390 -50 0 0 {name=l27
lab=vdd}
C {dsm_lab_b.sym} 390 50 0 0 {name=l28
lab=vss}
C {dsm_lab.sym} 520 -50 0 0 {name=l29
lab=vdd}
C {dsm_lab_b.sym} 520 50 0 0 {name=l30
lab=vss}
C {dsm_lab.sym} 710 -50 0 0 {name=l31
lab=vdd}
C {dsm_lab_b.sym} 710 50 0 0 {name=l32
lab=vss}
C {dsm_lab.sym} 840 -50 0 0 {name=l33
lab=vdd}
C {dsm_lab_b.sym} 840 50 0 0 {name=l34
lab=vss}
C {dsm_lab.sym} 730 80 0 0 {name=l35
lab=vdd}
C {dsm_lab_b.sym} 730 180 0 0 {name=l36
lab=vss}
C {dsm_lab.sym} 730 220 0 0 {name=l37
lab=vdd}
C {dsm_lab_b.sym} 730 320 0 0 {name=l38
lab=vss}
C {dsm_lab.sym} 1000 -50 0 0 {name=l39
lab=vdd}
C {dsm_lab_b.sym} 1000 50 0 0 {name=l40
lab=vss}
C {dsm_lab.sym} 1000 90 0 0 {name=l41
lab=vdd}
C {dsm_lab_b.sym} 1000 190 0 0 {name=l42
lab=vss}
C {dsm_lab.sym} 60 630 0 1 {name=l43
lab=clkb}
C {dsm_lab.sym} 60 650 0 1 {name=l44
lab=ph1d}
C {dsm_lab.sym} 120 590 0 0 {name=l45
lab=vdd}
C {dsm_lab_b.sym} 120 690 0 0 {name=l46
lab=vss}
C {dsm_lab.sym} 260 590 0 0 {name=l47
lab=vdd}
C {dsm_lab_b.sym} 260 690 0 0 {name=l48
lab=vss}
C {dsm_lab.sym} 390 590 0 0 {name=l49
lab=vdd}
C {dsm_lab_b.sym} 390 690 0 0 {name=l50
lab=vss}
C {dsm_lab.sym} 520 590 0 0 {name=l51
lab=vdd}
C {dsm_lab_b.sym} 520 690 0 0 {name=l52
lab=vss}
C {dsm_lab.sym} 710 590 0 0 {name=l53
lab=vdd}
C {dsm_lab_b.sym} 710 690 0 0 {name=l54
lab=vss}
C {dsm_lab.sym} 840 590 0 0 {name=l55
lab=vdd}
C {dsm_lab_b.sym} 840 690 0 0 {name=l56
lab=vss}
C {dsm_lab.sym} 730 720 0 0 {name=l57
lab=vdd}
C {dsm_lab_b.sym} 730 820 0 0 {name=l58
lab=vss}
C {dsm_lab.sym} 730 860 0 0 {name=l59
lab=vdd}
C {dsm_lab_b.sym} 730 960 0 0 {name=l60
lab=vss}
C {dsm_lab.sym} 1000 590 0 0 {name=l61
lab=vdd}
C {dsm_lab_b.sym} 1000 690 0 0 {name=l62
lab=vss}
C {dsm_lab.sym} 1000 730 0 0 {name=l63
lab=vdd}
C {dsm_lab_b.sym} 1000 830 0 0 {name=l64
lab=vss}
