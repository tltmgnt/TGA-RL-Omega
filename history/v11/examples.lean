-- Generated from locally checked Horn certificates. Kernel check pending unless recorded separately.

theorem tga_example_0 (p0 : Prop) (p1 : Prop) (p2 : Prop) (p3 : Prop) (p4 : Prop) (p5 : Prop) (p6 : Prop) (p7 : Prop) (p8 : Prop) (p9 : Prop) (p10 : Prop) (p11 : Prop) (p12 : Prop) (p13 : Prop) (p14 : Prop) (p15 : Prop) (p16 : Prop) (p17 : Prop) (p18 : Prop) (p19 : Prop) (p20 : Prop) (p21 : Prop) (p22 : Prop) (p23 : Prop) (p24 : Prop) (p25 : Prop) (p26 : Prop) (p27 : Prop) (p28 : Prop) (p29 : Prop) (p30 : Prop) (p31 : Prop) (p32 : Prop) (p33 : Prop) (p34 : Prop) (p35 : Prop) (p36 : Prop) (p37 : Prop) (p38 : Prop) (p39 : Prop) (p40 : Prop) (p41 : Prop) (f15 : p15) (f21 : p21) (f22 : p22) (f27 : p27) (f31 : p31) (r0 : p7 → p30) (r1 : p2 → p11 → p4) (r2 : p39 → p12) (r3 : p23 → p33 → p9) (r4 : p29 → p41) (r5 : p36 → p34) (r6 : p14 → p6) (r7 : p12 → p7) (r8 : p17 → p8) (r9 : p0 → p33 → p9) (r10 : p22 → p39) (r11 : p25 → p33 → p9) (r12 : p1 → p13) (r13 : p30 → p33 → p9) (r14 : p39 → p0) (r15 : p19 → p25) (r16 : p36 → p20) (r17 : p15 → p27 → p2) (r18 : p23 → p19) (r19 : p3 → p35 → p24) (r20 : p15 → p27 → p11) (r21 : p15 → p38 → p35) (r22 : p26 → p29) (r23 : p15 → p38 → p3) (r24 : p41 → p28) (r25 : p28 → p17) (r26 : p15 → p24 → p37) (r27 : p4 → p15 → p5) (r28 : p21 → p26) (r29 : p15 → p24 → p32) (r30 : p10 → p36) (r31 : p5 → p40 → p38) (r32 : p4 → p15 → p40) (r33 : p12 → p14) (r34 : p31 → p10) (r35 : p31 → p18) (r36 : p32 → p37 → p9) (r37 : p22 → p23) (r38 : p19 → p1) (r39 : p8 → p16) : p9 := by
  have h0 : p39 := r10 f22
  have h1 : p0 := r14 h0
  have h2 : p23 := r37 f22
  have h3 : p19 := r18 h2
  have h4 : p25 := r15 h3
  have h5 : p12 := r2 h0
  have h6 : p7 := r7 h5
  have h7 : p30 := r0 h6
  have h8 : p2 := r17 f15 f27
  have h9 : p11 := r20 f15 f27
  have h10 : p4 := r1 h8 h9
  have h11 : p5 := r27 h10 f15
  have h12 : p40 := r32 h10 f15
  have h13 : p38 := r31 h11 h12
  have h14 : p35 := r21 f15 h13
  have h15 : p3 := r23 f15 h13
  have h16 : p24 := r19 h15 h14
  have h17 : p37 := r26 f15 h16
  have h18 : p32 := r29 f15 h16
  have h19 : p9 := r36 h18 h17
  exact h19

theorem tga_example_1 (p0 : Prop) (p1 : Prop) (p2 : Prop) (p3 : Prop) (p4 : Prop) (p5 : Prop) (p6 : Prop) (p7 : Prop) (p8 : Prop) (p9 : Prop) (p10 : Prop) (p11 : Prop) (p12 : Prop) (p13 : Prop) (p14 : Prop) (p15 : Prop) (p16 : Prop) (p17 : Prop) (p18 : Prop) (p19 : Prop) (p20 : Prop) (p21 : Prop) (p22 : Prop) (p23 : Prop) (p24 : Prop) (p25 : Prop) (p26 : Prop) (p27 : Prop) (p28 : Prop) (p29 : Prop) (p30 : Prop) (p31 : Prop) (p32 : Prop) (p33 : Prop) (f5 : p5) (f14 : p14) (f22 : p22) (f24 : p24) (f27 : p27) (r0 : p1 → p33 → p7) (r1 : p7 → p33) (r2 : p31 → p30) (r3 : p11 → p3) (r4 : p4 → p26) (r5 : p13 → p18 → p23) (r6 : p22 → p23 → p33) (r7 : p25 → p28 → p6) (r8 : p22 → p24 → p13) (r9 : p28 → p24) (r10 : p32 → p25) (r11 : p4 → p8) (r12 : p27 → p32) (r13 : p9 → p29) (r14 : p32 → p9) (r15 : p10 → p16 → p6) (r16 : p6 → p16) (r17 : p23 → p13) (r18 : p23 → p18) (r19 : p27 → p4) (r20 : p8 → p12) (r21 : p22 → p24 → p18) (r22 : p7 → p22 → p16) (r23 : p30 → p0) (r24 : p29 → p17) (r25 : p22 → p23 → p1) (r26 : p21 → p15) (r27 : p4 → p28 → p6) (r28 : p7 → p22 → p10) (r29 : p3 → p19) (r30 : p4 → p20) (r31 : p6 → p28) (r32 : p6 → p10) (r33 : p15 → p11) (r34 : p0 → p2) (r35 : p26 → p28 → p6) (r36 : p7 → p1) (r37 : p14 → p21) (r38 : p32 → p31) : p6 := by
  have h0 : p32 := r12 f27
  have h1 : p25 := r10 h0
  have h2 : p4 := r19 f27
  have h3 : p26 := r4 h2
  have h4 : p13 := r8 f22 f24
  have h5 : p18 := r21 f22 f24
  have h6 : p23 := r5 h4 h5
  have h7 : p33 := r6 f22 h6
  have h8 : p1 := r25 f22 h6
  have h9 : p7 := r0 h8 h7
  have h10 : p16 := r22 h9 f22
  have h11 : p10 := r28 h9 f22
  have h12 : p6 := r15 h11 h10
  exact h12

theorem tga_example_2 (p0 : Prop) (p1 : Prop) (p2 : Prop) (p3 : Prop) (p4 : Prop) (p5 : Prop) (p6 : Prop) (p7 : Prop) (p8 : Prop) (p9 : Prop) (p10 : Prop) (p11 : Prop) (p12 : Prop) (p13 : Prop) (p14 : Prop) (p15 : Prop) (p16 : Prop) (p17 : Prop) (p18 : Prop) (p19 : Prop) (p20 : Prop) (p21 : Prop) (p22 : Prop) (p23 : Prop) (p24 : Prop) (p25 : Prop) (p26 : Prop) (p27 : Prop) (f2 : p2) (f21 : p21) (f27 : p27) (r0 : p0 → p17 → p10) (r1 : p0 → p6 → p23 → p7) (r2 : p0 → p26 → p11) (r3 : p9 → p11 → p4) (r4 : p1 → p3 → p7 → p16) (r5 : p4 → p5 → p19 → p23) (r6 : p14 → p17) (r7 : p2 → p3) (r8 : p9 → p10 → p7) (r9 : p6 → p18 → p21 → p22) (r10 : p5 → p10 → p9) (r11 : p1 → p4) (r12 : p2 → p18 → p24) (r13 : p6 → p22 → p15) (r14 : p22 → p27 → p23) (r15 : p0 → p11 → p9) (r16 : p7 → p18 → p19) (r17 : p24 → p25 → p23) (r18 : p13 → p15) (r19 : p21 → p25 → p0) (r20 : p13 → p20 → p17) (r21 : p6 → p10 → p25) (r22 : p20 → p23 → p11) (r23 : p26 → p15) (r24 : p13 → p24 → p19) (r25 : p23 → p17) (r26 : p5 → p16 → p23 → p9) (r27 : p12 → p15 → p11) (r28 : p5 → p16 → p25 → p8) (r29 : p3 → p12 → p8) (r30 : p22 → p23 → p24 → p8) (r31 : p7 → p12 → p21 → p8) (r32 : p5 → p16 → p0) (r33 : p3 → p24 → p25 → p18) (r34 : p3 → p12 → p19) (r35 : p9 → p25 → p13) (r36 : p3 → p5 → p9 → p12) (r37 : p21 → p25) (r38 : p3 → p23) (r39 : p23 → p26 → p1) (r40 : p2 → p5 → p17) (r41 : p18 → p19 → p2) (r42 : p4 → p12 → p16 → p1) (r43 : p7 → p9 → p11) (r44 : p6 → p11 → p21 → p15) (r45 : p2 → p11 → p24 → p7) (r46 : p4 → p7 → p23 → p24) (r47 : p0 → p16 → p1) (r48 : p1 → p6 → p10) (r49 : p20 → p24 → p5) (r50 : p7 → p18 → p25) (r51 : p0 → p9 → p4) (r52 : p0 → p9 → p19 → p3) (r53 : p9 → p0) (r54 : p0 → p2) (r55 : p8 → p19 → p25 → p20) : p3 := by
  have h0 : p3 := r7 f2
  exact h0

theorem tga_example_3 (p0 : Prop) (p1 : Prop) (p2 : Prop) (p3 : Prop) (p4 : Prop) (p5 : Prop) (p6 : Prop) (p7 : Prop) (p8 : Prop) (p9 : Prop) (p10 : Prop) (p11 : Prop) (p12 : Prop) (p13 : Prop) (p14 : Prop) (p15 : Prop) (p16 : Prop) (p17 : Prop) (p18 : Prop) (p19 : Prop) (p20 : Prop) (p21 : Prop) (p22 : Prop) (p23 : Prop) (p24 : Prop) (p25 : Prop) (p26 : Prop) (p27 : Prop) (p28 : Prop) (p29 : Prop) (p30 : Prop) (p31 : Prop) (p32 : Prop) (p33 : Prop) (p34 : Prop) (p35 : Prop) (p36 : Prop) (p37 : Prop) (p38 : Prop) (p39 : Prop) (p40 : Prop) (p41 : Prop) (f18 : p18) (f19 : p19) (f31 : p31) (f33 : p33) (f41 : p41) (r0 : p40 → p13) (r1 : p2 → p26 → p9) (r2 : p2 → p6) (r3 : p25 → p22) (r4 : p35 → p4) (r5 : p15 → p36 → p9) (r6 : p40 → p14) (r7 : p31 → p2) (r8 : p17 → p12) (r9 : p0 → p35) (r10 : p19 → p33 → p1) (r11 : p12 → p24) (r12 : p33 → p39 → p15) (r13 : p28 → p29 → p39) (r14 : p41 → p37) (r15 : p25 → p11) (r16 : p31 → p40) (r17 : p3 → p38) (r18 : p12 → p7) (r19 : p19 → p33 → p16) (r20 : p30 → p32) (r21 : p31 → p30) (r22 : p24 → p20) (r23 : p23 → p33 → p28) (r24 : p37 → p21) (r25 : p1 → p16 → p34) (r26 : p23 → p33 → p29) (r27 : p5 → p26 → p9) (r28 : p24 → p27) (r29 : p22 → p26 → p9) (r30 : p8 → p10 → p23) (r31 : p32 → p25) (r32 : p21 → p0) (r33 : p33 → p34 → p10) (r34 : p33 → p39 → p36) (r35 : p13 → p5) (r36 : p26 → p32 → p9) (r37 : p4 → p3) (r38 : p18 → p17) (r39 : p33 → p34 → p8) : p9 := by
  have h0 : p30 := r21 f31
  have h1 : p32 := r20 h0
  have h2 : p25 := r31 h1
  have h3 : p22 := r3 h2
  have h4 : p2 := r7 f31
  have h5 : p40 := r16 f31
  have h6 : p13 := r0 h5
  have h7 : p5 := r35 h6
  have h8 : p1 := r10 f19 f33
  have h9 : p16 := r19 f19 f33
  have h10 : p34 := r25 h8 h9
  have h11 : p10 := r33 f33 h10
  have h12 : p8 := r39 f33 h10
  have h13 : p23 := r30 h12 h11
  have h14 : p28 := r23 h13 f33
  have h15 : p29 := r26 h13 f33
  have h16 : p39 := r13 h14 h15
  have h17 : p15 := r12 f33 h16
  have h18 : p36 := r34 f33 h16
  have h19 : p9 := r5 h17 h18
  exact h19

theorem tga_example_4 (p0 : Prop) (p1 : Prop) (p2 : Prop) (p3 : Prop) (p4 : Prop) (p5 : Prop) (p6 : Prop) (p7 : Prop) (p8 : Prop) (p9 : Prop) (p10 : Prop) (p11 : Prop) (p12 : Prop) (p13 : Prop) (p14 : Prop) (p15 : Prop) (p16 : Prop) (p17 : Prop) (p18 : Prop) (p19 : Prop) (p20 : Prop) (p21 : Prop) (p22 : Prop) (p23 : Prop) (p24 : Prop) (p25 : Prop) (p26 : Prop) (p27 : Prop) (p28 : Prop) (p29 : Prop) (p30 : Prop) (p31 : Prop) (p32 : Prop) (p33 : Prop) (p34 : Prop) (p35 : Prop) (p36 : Prop) (p37 : Prop) (p38 : Prop) (p39 : Prop) (p40 : Prop) (p41 : Prop) (p42 : Prop) (p43 : Prop) (p44 : Prop) (p45 : Prop) (p46 : Prop) (p47 : Prop) (p48 : Prop) (p49 : Prop) (p50 : Prop) (p51 : Prop) (p52 : Prop) (p53 : Prop) (p54 : Prop) (p55 : Prop) (p56 : Prop) (p57 : Prop) (f11 : p11) (f15 : p15) (f18 : p18) (f45 : p45) (f46 : p46) (r0 : p1 → p20 → p6) (r1 : p21 → p49 → p41) (r2 : p45 → p33) (r3 : p41 → p21) (r4 : p43 → p50) (r5 : p6 → p34) (r6 : p2 → p11 → p56) (r7 : p55 → p39) (r8 : p45 → p43) (r9 : p31 → p52 → p9) (r10 : p11 → p23 → p27) (r11 : p34 → p54 → p6) (r12 : p3 → p34 → p6) (r13 : p23 → p56) (r14 : p30 → p57 → p2) (r15 : p26 → p34 → p6) (r16 : p9 → p52) (r17 : p9 → p11 → p57) (r18 : p46 → p8) (r19 : p43 → p37) (r20 : p46 → p0) (r21 : p2 → p57) (r22 : p47 → p56 → p23) (r23 : p33 → p26) (r24 : p45 → p36) (r25 : p11 → p41 → p20) (r26 : p4 → p51) (r27 : p9 → p31) (r28 : p11 → p23 → p25) (r29 : p43 → p42) (r30 : p11 → p18 → p52) (r31 : p11 → p48 → p21) (r32 : p10 → p17) (r33 : p23 → p47) (r34 : p35 → p29) (r35 : p7 → p34 → p6) (r36 : p50 → p54) (r37 : p2 → p11 → p47) (r38 : p11 → p18 → p31) (r39 : p32 → p5) (r40 : p6 → p20) (r41 : p42 → p14) (r42 : p34 → p50 → p6) (r43 : p41 → p49) (r44 : p19 → p3) (r45 : p11 → p41 → p1) (r46 : p29 → p12) (r47 : p45 → p22) (r48 : p12 → p40) (r49 : p48 → p27) (r50 : p17 → p4) (r51 : p9 → p11 → p30) (r52 : p0 → p24) (r53 : p32 → p53) (r54 : p25 → p27 → p48) (r55 : p11 → p48 → p49) (r56 : p6 → p1) (r57 : p34 → p18) (r58 : p36 → p19) (r59 : p48 → p25) (r60 : p39 → p35) (r61 : p40 → p13) (r62 : p2 → p30) (r63 : p13 → p10) (r64 : p36 → p7) (r65 : p43 → p16) (r66 : p24 → p28) (r67 : p15 → p55) (r68 : p44 → p38) (r69 : p46 → p32) (r70 : p0 → p44) (r71 : p22 → p34 → p6) : p6 := by
  have h0 : p33 := r2 f45
  have h1 : p26 := r23 h0
  have h2 : p43 := r8 f45
  have h3 : p50 := r4 h2
  have h4 : p36 := r24 f45
  have h5 : p7 := r64 h4
  have h6 : p19 := r58 h4
  have h7 : p3 := r44 h6
  have h8 : p54 := r36 h3
  have h9 : p22 := r47 f45
  have h10 : p52 := r30 f11 f18
  have h11 : p31 := r38 f11 f18
  have h12 : p9 := r9 h11 h10
  have h13 : p57 := r17 h12 f11
  have h14 : p30 := r51 h12 f11
  have h15 : p2 := r14 h14 h13
  have h16 : p56 := r6 h15 f11
  have h17 : p47 := r37 h15 f11
  have h18 : p23 := r22 h17 h16
  have h19 : p27 := r10 f11 h18
  have h20 : p25 := r28 f11 h18
  have h21 : p48 := r54 h20 h19
  have h22 : p21 := r31 f11 h21
  have h23 : p49 := r55 f11 h21
  have h24 : p41 := r1 h22 h23
  have h25 : p20 := r25 f11 h24
  have h26 : p1 := r45 f11 h24
  have h27 : p6 := r0 h26 h25
  exact h27

theorem tga_example_5 (p0 : Prop) (p1 : Prop) (p2 : Prop) (p3 : Prop) (p4 : Prop) (p5 : Prop) (p6 : Prop) (p7 : Prop) (p8 : Prop) (p9 : Prop) (p10 : Prop) (p11 : Prop) (p12 : Prop) (p13 : Prop) (p14 : Prop) (p15 : Prop) (p16 : Prop) (p17 : Prop) (p18 : Prop) (p19 : Prop) (p20 : Prop) (p21 : Prop) (p22 : Prop) (p23 : Prop) (p24 : Prop) (p25 : Prop) (p26 : Prop) (p27 : Prop) (f8 : p8) (f12 : p12) (f16 : p16) (r0 : p2 → p3 → p8) (r1 : p7 → p9 → p18 → p8) (r2 : p16 → p0) (r3 : p2 → p11 → p24) (r4 : p10 → p26 → p27 → p13) (r5 : p2 → p17 → p13) (r6 : p11 → p9) (r7 : p15 → p18 → p16) (r8 : p1 → p13) (r9 : p21 → p26 → p0) (r10 : p10 → p20 → p17) (r11 : p15 → p21 → p23 → p7) (r12 : p17 → p20 → p21 → p0) (r13 : p11 → p15 → p12) (r14 : p5 → p25 → p9) (r15 : p6 → p8 → p17) (r16 : p3 → p12 → p17 → p14) (r17 : p2 → p14 → p4) (r18 : p5 → p3) (r19 : p16 → p14) (r20 : p11 → p12 → p22 → p10) (r21 : p0 → p8 → p16) (r22 : p13 → p23 → p12) (r23 : p3 → p14 → p12) (r24 : p2 → p21 → p3) (r25 : p0 → p27 → p14) (r26 : p2 → p12) (r27 : p16 → p1) (r28 : p19 → p17) (r29 : p7 → p22) (r30 : p2 → p6 → p14) (r31 : p3 → p11 → p1) (r32 : p0 → p25 → p27) (r33 : p9 → p27 → p10) (r34 : p3 → p23 → p24) (r35 : p23 → p0) (r36 : p2 → p17 → p10) (r37 : p9 → p20 → p25) (r38 : p23 → p25 → p7) (r39 : p24 → p3) (r40 : p17 → p26 → p25) (r41 : p18 → p3) (r42 : p8 → p25 → p6) (r43 : p12 → p25) (r44 : p5 → p26 → p4) (r45 : p9 → p19 → p23) (r46 : p1 → p9 → p7) (r47 : p14 → p19 → p23 → p17) (r48 : p2 → p19 → p27 → p16) (r49 : p14 → p22 → p17) (r50 : p15 → p14) (r51 : p2 → p23) (r52 : p8 → p12 → p25 → p17) (r53 : p4 → p10) (r54 : p27 → p1) : p13 := by
  have h0 : p1 := r27 f16
  have h1 : p13 := r8 h0
  exact h1
