theorem deep_0
    (p0 : Prop) (p1 : Prop) (p2 : Prop) (p3 : Prop) (p4 : Prop) (p5 : Prop) (p6 : Prop) (p7 : Prop) (p8 : Prop) (p9 : Prop) (p10 : Prop) (p11 : Prop) (p12 : Prop) (p13 : Prop) (p14 : Prop) (p15 : Prop) (p16 : Prop) (p17 : Prop) (p18 : Prop) (p19 : Prop) (p20 : Prop) (p21 : Prop) (p22 : Prop) (p23 : Prop) (p24 : Prop) (p25 : Prop) (p26 : Prop) (p27 : Prop) (p28 : Prop) (p29 : Prop) (p30 : Prop) (p31 : Prop) (p32 : Prop) (p33 : Prop) (p34 : Prop) (p35 : Prop) (p36 : Prop) (p37 : Prop) (p38 : Prop) (p39 : Prop) (p40 : Prop) (p41 : Prop) (p42 : Prop) (p43 : Prop) (p44 : Prop) (p45 : Prop) (p46 : Prop) (p47 : Prop) (p48 : Prop) (p49 : Prop) (p50 : Prop) (p51 : Prop) (p52 : Prop) (p53 : Prop) (p54 : Prop) (p55 : Prop) (p56 : Prop) (p57 : Prop) (p58 : Prop) (p59 : Prop) (p60 : Prop) (p61 : Prop)
    (f3 : p3)
    (f5 : p5)
    (f15 : p15)
    (f20 : p20)
    (r0 : p51 → p1)
    (r1 : p54 → p55 → p59)
    (r2 : p38 → p49 → p30)
    (r3 : p5 → p22 → p27)
    (r4 : p10 → p48 → p33)
    (r5 : p3 → p14)
    (r6 : p5 → p19 → p32)
    (r7 : p54 → p42)
    (r8 : p58 → p8)
    (r9 : p17 → p21)
    (r10 : p5 → p18 → p29)
    (r11 : p60 → p54)
    (r12 : p21 → p37)
    (r13 : p17 → p4)
    (r14 : p47 → p56 → p22)
    (r15 : p1 → p41)
    (r16 : p35 → p16)
    (r17 : p3 → p60)
    (r18 : p17 → p58)
    (r19 : p5 → p33 → p61)
    (r20 : p23 → p43 → p25)
    (r21 : p3 → p17)
    (r22 : p58 → p11)
    (r23 : p26 → p61 → p18)
    (r24 : p5 → p25 → p46)
    (r25 : p34 → p55 → p59)
    (r26 : p41 → p57)
    (r27 : p15 → p34)
    (r28 : p51 → p55 → p59)
    (r29 : p29 → p45 → p0)
    (r30 : p5 → p30 → p48)
    (r31 : p27 → p50 → p59)
    (r32 : p11 → p55 → p59)
    (r33 : p21 → p55 → p59)
    (r34 : p5 → p18 → p45)
    (r35 : p5 → p7 → p49)
    (r36 : p8 → p6)
    (r37 : p5 → p19 → p44)
    (r38 : p3 → p28)
    (r39 : p15 → p9)
    (r40 : p4 → p55 → p59)
    (r41 : p32 → p44 → p7)
    (r42 : p24 → p46 → p19)
    (r43 : p5 → p25 → p24)
    (r44 : p36 → p35)
    (r45 : p5 → p22 → p50)
    (r46 : p5 → p20 → p23)
    (r47 : p51 → p13)
    (r48 : p12 → p39)
    (r49 : p0 → p5 → p47)
    (r50 : p3 → p51)
    (r51 : p42 → p55 → p59)
    (r52 : p6 → p55 → p59)
    (r53 : p5 → p30 → p10)
    (r54 : p17 → p12)
    (r55 : p2 → p55 → p59)
    (r56 : p35 → p52)
    (r57 : p8 → p40)
    (r58 : p36 → p53)
    (r59 : p13 → p31)
    (r60 : p5 → p33 → p26)
    (r61 : p4 → p2)
    (r62 : p5 → p20 → p43)
    (r63 : p5 → p7 → p38)
    (r64 : p60 → p36)
    (r65 : p0 → p5 → p56)
    : p59 := by
  have h0 : p23 := r46 f5 f20
  have h1 : p43 := r62 f5 f20
  have h2 : p25 := r20 h0 h1
  have h3 : p24 := r43 f5 h2
  have h4 : p46 := r24 f5 h2
  have h5 : p19 := r42 h3 h4
  have h6 : p32 := r6 f5 h5
  have h7 : p44 := r37 f5 h5
  have h8 : p7 := r41 h6 h7
  have h9 : p38 := r63 f5 h8
  have h10 : p49 := r35 f5 h8
  have h11 : p30 := r2 h9 h10
  have h12 : p10 := r53 f5 h11
  have h13 : p48 := r30 f5 h11
  have h14 : p33 := r4 h12 h13
  have h15 : p26 := r60 f5 h14
  have h16 : p61 := r19 f5 h14
  have h17 : p18 := r23 h15 h16
  have h18 : p29 := r10 f5 h17
  have h19 : p45 := r34 f5 h17
  have h20 : p0 := r29 h18 h19
  have h21 : p47 := r49 h20 f5
  have h22 : p56 := r65 h20 f5
  have h23 : p22 := r14 h21 h22
  have h24 : p27 := r3 f5 h23
  have h25 : p50 := r45 f5 h23
  have h26 : p59 := r31 h24 h25
  exact h26

theorem deep_2
    (p0 : Prop) (p1 : Prop) (p2 : Prop) (p3 : Prop) (p4 : Prop) (p5 : Prop) (p6 : Prop) (p7 : Prop) (p8 : Prop) (p9 : Prop) (p10 : Prop) (p11 : Prop) (p12 : Prop) (p13 : Prop) (p14 : Prop) (p15 : Prop) (p16 : Prop) (p17 : Prop) (p18 : Prop) (p19 : Prop) (p20 : Prop) (p21 : Prop) (p22 : Prop) (p23 : Prop) (p24 : Prop) (p25 : Prop) (p26 : Prop) (p27 : Prop) (p28 : Prop) (p29 : Prop) (p30 : Prop) (p31 : Prop) (p32 : Prop) (p33 : Prop) (p34 : Prop) (p35 : Prop) (p36 : Prop) (p37 : Prop) (p38 : Prop) (p39 : Prop) (p40 : Prop) (p41 : Prop) (p42 : Prop) (p43 : Prop) (p44 : Prop) (p45 : Prop) (p46 : Prop) (p47 : Prop) (p48 : Prop) (p49 : Prop) (p50 : Prop) (p51 : Prop) (p52 : Prop) (p53 : Prop) (p54 : Prop) (p55 : Prop) (p56 : Prop) (p57 : Prop) (p58 : Prop) (p59 : Prop) (p60 : Prop) (p61 : Prop) (p62 : Prop) (p63 : Prop) (p64 : Prop) (p65 : Prop) (p66 : Prop) (p67 : Prop)
    (f8 : p8)
    (f28 : p28)
    (f32 : p32)
    (f65 : p65)
    (r0 : p40 → p62)
    (r1 : p11 → p56)
    (r2 : p7 → p21 → p23)
    (r3 : p8 → p15 → p2)
    (r4 : p8 → p31 → p45)
    (r5 : p8 → p18 → p24)
    (r6 : p28 → p63)
    (r7 : p3 → p8 → p59)
    (r8 : p8 → p32 → p39)
    (r9 : p9 → p48)
    (r10 : p5 → p11)
    (r11 : p40 → p50)
    (r12 : p8 → p38 → p25)
    (r13 : p44 → p62 → p19)
    (r14 : p10 → p55)
    (r15 : p12 → p44 → p19)
    (r16 : p9 → p1)
    (r17 : p62 → p67)
    (r18 : p1 → p37)
    (r19 : p8 → p53 → p43)
    (r20 : p8 → p32 → p29)
    (r21 : p29 → p39 → p0)
    (r22 : p46 → p12)
    (r23 : p44 → p63 → p19)
    (r24 : p8 → p61 → p54)
    (r25 : p44 → p46 → p19)
    (r26 : p8 → p15 → p35)
    (r27 : p9 → p44 → p19)
    (r28 : p8 → p23 → p64)
    (r29 : p44 → p55 → p19)
    (r30 : p65 → p9)
    (r31 : p57 → p33)
    (r32 : p55 → p52)
    (r33 : p34 → p30)
    (r34 : p13 → p27)
    (r35 : p5 → p16)
    (r36 : p65 → p22)
    (r37 : p0 → p8 → p21)
    (r38 : p3 → p8 → p26)
    (r39 : p65 → p13)
    (r40 : p16 → p60)
    (r41 : p46 → p58)
    (r42 : p26 → p59 → p19)
    (r43 : p41 → p36)
    (r44 : p63 → p41)
    (r45 : p16 → p44 → p19)
    (r46 : p1 → p44 → p19)
    (r47 : p10 → p57)
    (r48 : p6 → p25 → p53)
    (r49 : p4 → p64 → p61)
    (r50 : p24 → p47 → p3)
    (r51 : p8 → p61 → p17)
    (r52 : p48 → p49)
    (r53 : p9 → p5)
    (r54 : p8 → p53 → p66)
    (r55 : p13 → p51)
    (r56 : p8 → p18 → p47)
    (r57 : p22 → p44 → p19)
    (r58 : p8 → p23 → p4)
    (r59 : p8 → p31 → p14)
    (r60 : p8 → p38 → p6)
    (r61 : p27 → p42)
    (r62 : p0 → p8 → p7)
    (r63 : p14 → p45 → p18)
    (r64 : p48 → p10)
    (r65 : p9 → p46)
    (r66 : p43 → p66 → p31)
    (r67 : p11 → p44 → p19)
    (r68 : p17 → p54 → p15)
    (r69 : p63 → p40)
    (r70 : p2 → p35 → p38)
    (r71 : p48 → p34)
    (r72 : p50 → p20)
    : p19 := by
  have h0 : p29 := r20 f8 f32
  have h1 : p39 := r8 f8 f32
  have h2 : p0 := r21 h0 h1
  have h3 : p7 := r62 h2 f8
  have h4 : p21 := r37 h2 f8
  have h5 : p23 := r2 h3 h4
  have h6 : p4 := r58 f8 h5
  have h7 : p64 := r28 f8 h5
  have h8 : p61 := r49 h6 h7
  have h9 : p17 := r51 f8 h8
  have h10 : p54 := r24 f8 h8
  have h11 : p15 := r68 h9 h10
  have h12 : p2 := r3 f8 h11
  have h13 : p35 := r26 f8 h11
  have h14 : p38 := r70 h12 h13
  have h15 : p6 := r60 f8 h14
  have h16 : p25 := r12 f8 h14
  have h17 : p53 := r48 h15 h16
  have h18 : p43 := r19 f8 h17
  have h19 : p66 := r54 f8 h17
  have h20 : p31 := r66 h18 h19
  have h21 : p14 := r59 f8 h20
  have h22 : p45 := r4 f8 h20
  have h23 : p18 := r63 h21 h22
  have h24 : p24 := r5 f8 h23
  have h25 : p47 := r56 f8 h23
  have h26 : p3 := r50 h24 h25
  have h27 : p26 := r38 h26 f8
  have h28 : p59 := r7 h26 f8
  have h29 : p19 := r42 h27 h28
  exact h29

theorem deep_4
    (p0 : Prop) (p1 : Prop) (p2 : Prop) (p3 : Prop) (p4 : Prop) (p5 : Prop) (p6 : Prop) (p7 : Prop) (p8 : Prop) (p9 : Prop) (p10 : Prop) (p11 : Prop) (p12 : Prop) (p13 : Prop) (p14 : Prop) (p15 : Prop) (p16 : Prop) (p17 : Prop) (p18 : Prop) (p19 : Prop) (p20 : Prop) (p21 : Prop) (p22 : Prop) (p23 : Prop) (p24 : Prop) (p25 : Prop) (p26 : Prop) (p27 : Prop) (p28 : Prop) (p29 : Prop) (p30 : Prop) (p31 : Prop) (p32 : Prop) (p33 : Prop) (p34 : Prop) (p35 : Prop) (p36 : Prop) (p37 : Prop) (p38 : Prop) (p39 : Prop) (p40 : Prop) (p41 : Prop) (p42 : Prop) (p43 : Prop) (p44 : Prop) (p45 : Prop) (p46 : Prop) (p47 : Prop) (p48 : Prop) (p49 : Prop) (p50 : Prop) (p51 : Prop) (p52 : Prop) (p53 : Prop) (p54 : Prop) (p55 : Prop) (p56 : Prop) (p57 : Prop) (p58 : Prop) (p59 : Prop) (p60 : Prop) (p61 : Prop) (p62 : Prop) (p63 : Prop) (p64 : Prop) (p65 : Prop) (p66 : Prop) (p67 : Prop)
    (f23 : p23)
    (f42 : p42)
    (f53 : p53)
    (f58 : p58)
    (r0 : p51 → p44)
    (r1 : p51 → p41)
    (r2 : p63 → p18)
    (r3 : p26 → p52 → p7)
    (r4 : p53 → p27)
    (r5 : p61 → p67)
    (r6 : p51 → p9)
    (r7 : p11 → p26 → p7)
    (r8 : p53 → p51)
    (r9 : p50 → p63)
    (r10 : p6 → p26 → p7)
    (r11 : p50 → p14)
    (r12 : p14 → p26 → p7)
    (r13 : p26 → p66 → p7)
    (r14 : p0 → p23 → p21)
    (r15 : p47 → p66)
    (r16 : p58 → p48)
    (r17 : p48 → p50)
    (r18 : p55 → p38)
    (r19 : p2 → p26 → p7)
    (r20 : p40 → p43 → p39)
    (r21 : p23 → p60 → p5)
    (r22 : p41 → p3)
    (r23 : p34 → p25)
    (r24 : p23 → p64 → p1)
    (r25 : p23 → p42 → p43)
    (r26 : p26 → p28 → p7)
    (r27 : p4 → p16 → p49)
    (r28 : p26 → p51 → p7)
    (r29 : p26 → p27 → p7)
    (r30 : p58 → p52)
    (r31 : p1 → p32 → p7)
    (r32 : p9 → p28)
    (r33 : p23 → p42 → p40)
    (r34 : p23 → p64 → p32)
    (r35 : p26 → p55 → p7)
    (r36 : p0 → p23 → p54)
    (r37 : p31 → p65 → p10)
    (r38 : p58 → p62)
    (r39 : p23 → p39 → p31)
    (r40 : p23 → p49 → p30)
    (r41 : p62 → p2)
    (r42 : p12 → p55)
    (r43 : p51 → p59)
    (r44 : p47 → p35)
    (r45 : p23 → p39 → p65)
    (r46 : p52 → p19)
    (r47 : p23 → p24 → p56)
    (r48 : p15 → p23 → p13)
    (r49 : p22 → p23 → p20)
    (r50 : p27 → p17)
    (r51 : p58 → p33)
    (r52 : p15 → p23 → p37)
    (r53 : p10 → p23 → p16)
    (r54 : p23 → p24 → p46)
    (r55 : p8 → p20 → p60)
    (r56 : p29 → p30 → p15)
    (r57 : p28 → p36)
    (r58 : p46 → p56 → p64)
    (r59 : p13 → p37 → p22)
    (r60 : p59 → p45)
    (r61 : p23 → p49 → p29)
    (r62 : p22 → p23 → p8)
    (r63 : p53 → p47)
    (r64 : p55 → p11)
    (r65 : p52 → p12)
    (r66 : p10 → p23 → p4)
    (r67 : p27 → p6)
    (r68 : p47 → p61)
    (r69 : p55 → p34)
    (r70 : p23 → p60 → p57)
    (r71 : p21 → p54 → p24)
    (r72 : p5 → p57 → p0)
    : p7 := by
  have h0 : p40 := r33 f23 f42
  have h1 : p43 := r25 f23 f42
  have h2 : p39 := r20 h0 h1
  have h3 : p31 := r39 f23 h2
  have h4 : p65 := r45 f23 h2
  have h5 : p10 := r37 h3 h4
  have h6 : p4 := r66 h5 f23
  have h7 : p16 := r53 h5 f23
  have h8 : p49 := r27 h6 h7
  have h9 : p29 := r61 f23 h8
  have h10 : p30 := r40 f23 h8
  have h11 : p15 := r56 h9 h10
  have h12 : p13 := r48 h11 f23
  have h13 : p37 := r52 h11 f23
  have h14 : p22 := r59 h12 h13
  have h15 : p8 := r62 h14 f23
  have h16 : p20 := r49 h14 f23
  have h17 : p60 := r55 h15 h16
  have h18 : p5 := r21 f23 h17
  have h19 : p57 := r70 f23 h17
  have h20 : p0 := r72 h18 h19
  have h21 : p21 := r14 h20 f23
  have h22 : p54 := r36 h20 f23
  have h23 : p24 := r71 h21 h22
  have h24 : p46 := r54 f23 h23
  have h25 : p56 := r47 f23 h23
  have h26 : p64 := r58 h24 h25
  have h27 : p1 := r24 f23 h26
  have h28 : p32 := r34 f23 h26
  have h29 : p7 := r31 h27 h28
  exact h29

theorem deep_6
    (p0 : Prop) (p1 : Prop) (p2 : Prop) (p3 : Prop) (p4 : Prop) (p5 : Prop) (p6 : Prop) (p7 : Prop) (p8 : Prop) (p9 : Prop) (p10 : Prop) (p11 : Prop) (p12 : Prop) (p13 : Prop) (p14 : Prop) (p15 : Prop) (p16 : Prop) (p17 : Prop) (p18 : Prop) (p19 : Prop) (p20 : Prop) (p21 : Prop) (p22 : Prop) (p23 : Prop) (p24 : Prop) (p25 : Prop) (p26 : Prop) (p27 : Prop) (p28 : Prop) (p29 : Prop) (p30 : Prop) (p31 : Prop) (p32 : Prop) (p33 : Prop) (p34 : Prop) (p35 : Prop) (p36 : Prop) (p37 : Prop) (p38 : Prop) (p39 : Prop) (p40 : Prop) (p41 : Prop) (p42 : Prop) (p43 : Prop) (p44 : Prop) (p45 : Prop) (p46 : Prop) (p47 : Prop) (p48 : Prop) (p49 : Prop) (p50 : Prop) (p51 : Prop) (p52 : Prop) (p53 : Prop) (p54 : Prop) (p55 : Prop)
    (f14 : p14)
    (f21 : p21)
    (f28 : p28)
    (f32 : p32)
    (r0 : p1 → p32 → p37)
    (r1 : p43 → p51)
    (r2 : p47 → p33)
    (r3 : p43 → p47)
    (r4 : p20 → p49 → p34)
    (r5 : p9 → p42 → p34)
    (r6 : p14 → p32 → p39)
    (r7 : p2 → p7)
    (r8 : p5 → p36)
    (r9 : p17 → p32 → p15)
    (r10 : p27 → p55 → p0)
    (r11 : p51 → p3)
    (r12 : p12 → p13 → p29)
    (r13 : p21 → p54)
    (r14 : p8 → p11)
    (r15 : p36 → p18)
    (r16 : p35 → p46 → p22)
    (r17 : p3 → p20 → p34)
    (r18 : p48 → p31)
    (r19 : p37 → p52 → p6)
    (r20 : p7 → p49)
    (r21 : p21 → p19)
    (r22 : p17 → p32 → p16)
    (r23 : p7 → p26)
    (r24 : p28 → p2)
    (r25 : p32 → p53 → p46)
    (r26 : p38 → p4)
    (r27 : p0 → p32 → p40)
    (r28 : p8 → p20 → p34)
    (r29 : p28 → p43)
    (r30 : p11 → p20 → p34)
    (r31 : p14 → p32 → p50)
    (r32 : p2 → p25)
    (r33 : p6 → p32 → p12)
    (r34 : p29 → p32 → p42)
    (r35 : p19 → p48)
    (r36 : p5 → p41)
    (r37 : p0 → p32 → p30)
    (r38 : p29 → p32 → p9)
    (r39 : p43 → p23)
    (r40 : p32 → p53 → p35)
    (r41 : p30 → p40 → p17)
    (r42 : p20 → p26 → p34)
    (r43 : p39 → p50 → p53)
    (r44 : p6 → p32 → p13)
    (r45 : p48 → p8)
    (r46 : p51 → p24)
    (r47 : p51 → p38)
    (r48 : p47 → p5)
    (r49 : p20 → p24 → p34)
    (r50 : p22 → p32 → p55)
    (r51 : p1 → p32 → p52)
    (r52 : p10 → p44)
    (r53 : p20 → p47 → p34)
    (r54 : p28 → p45)
    (r55 : p20 → p45 → p34)
    (r56 : p15 → p16 → p1)
    (r57 : p22 → p32 → p27)
    (r58 : p45 → p10)
    : p34 := by
  have h0 : p39 := r6 f14 f32
  have h1 : p50 := r31 f14 f32
  have h2 : p53 := r43 h0 h1
  have h3 : p35 := r40 f32 h2
  have h4 : p46 := r25 f32 h2
  have h5 : p22 := r16 h3 h4
  have h6 : p27 := r57 h5 f32
  have h7 : p55 := r50 h5 f32
  have h8 : p0 := r10 h6 h7
  have h9 : p30 := r37 h8 f32
  have h10 : p40 := r27 h8 f32
  have h11 : p17 := r41 h9 h10
  have h12 : p15 := r9 h11 f32
  have h13 : p16 := r22 h11 f32
  have h14 : p1 := r56 h12 h13
  have h15 : p37 := r0 h14 f32
  have h16 : p52 := r51 h14 f32
  have h17 : p6 := r19 h15 h16
  have h18 : p12 := r33 h17 f32
  have h19 : p13 := r44 h17 f32
  have h20 : p29 := r12 h18 h19
  have h21 : p9 := r38 h20 f32
  have h22 : p42 := r34 h20 f32
  have h23 : p34 := r5 h21 h22
  exact h23

theorem deep_8
    (p0 : Prop) (p1 : Prop) (p2 : Prop) (p3 : Prop) (p4 : Prop) (p5 : Prop) (p6 : Prop) (p7 : Prop) (p8 : Prop) (p9 : Prop) (p10 : Prop) (p11 : Prop) (p12 : Prop) (p13 : Prop) (p14 : Prop) (p15 : Prop) (p16 : Prop) (p17 : Prop) (p18 : Prop) (p19 : Prop) (p20 : Prop) (p21 : Prop) (p22 : Prop) (p23 : Prop) (p24 : Prop) (p25 : Prop) (p26 : Prop) (p27 : Prop) (p28 : Prop) (p29 : Prop) (p30 : Prop) (p31 : Prop) (p32 : Prop) (p33 : Prop) (p34 : Prop) (p35 : Prop) (p36 : Prop) (p37 : Prop) (p38 : Prop) (p39 : Prop) (p40 : Prop) (p41 : Prop) (p42 : Prop) (p43 : Prop) (p44 : Prop) (p45 : Prop) (p46 : Prop) (p47 : Prop) (p48 : Prop) (p49 : Prop) (p50 : Prop) (p51 : Prop) (p52 : Prop) (p53 : Prop) (p54 : Prop) (p55 : Prop) (p56 : Prop) (p57 : Prop) (p58 : Prop) (p59 : Prop) (p60 : Prop) (p61 : Prop)
    (f15 : p15)
    (f31 : p31)
    (f53 : p53)
    (f58 : p58)
    (r0 : p11 → p58 → p8)
    (r1 : p53 → p58 → p30)
    (r2 : p22 → p58 → p20)
    (r3 : p2 → p57 → p28)
    (r4 : p19 → p55 → p7)
    (r5 : p16 → p44)
    (r6 : p5 → p58 → p4)
    (r7 : p50 → p47)
    (r8 : p54 → p35)
    (r9 : p54 → p0)
    (r10 : p31 → p21)
    (r11 : p18 → p25 → p29)
    (r12 : p5 → p58 → p41)
    (r13 : p6 → p12)
    (r14 : p26 → p58 → p18)
    (r15 : p2 → p56)
    (r16 : p6 → p51)
    (r17 : p15 → p45)
    (r18 : p26 → p58 → p25)
    (r19 : p29 → p58 → p61)
    (r20 : p6 → p34)
    (r21 : p6 → p2)
    (r22 : p10 → p58 → p55)
    (r23 : p59 → p33)
    (r24 : p54 → p52)
    (r25 : p7 → p58 → p36)
    (r26 : p54 → p6)
    (r27 : p31 → p32)
    (r28 : p6 → p37)
    (r29 : p47 → p16)
    (r30 : p2 → p49)
    (r31 : p44 → p60)
    (r32 : p52 → p13)
    (r33 : p46 → p58 → p48)
    (r34 : p15 → p54)
    (r35 : p50 → p38)
    (r36 : p54 → p40)
    (r37 : p53 → p58 → p23)
    (r38 : p46 → p58 → p39)
    (r39 : p45 → p57 → p28)
    (r40 : p6 → p57 → p28)
    (r41 : p33 → p27)
    (r42 : p54 → p17)
    (r43 : p10 → p58 → p19)
    (r44 : p31 → p42)
    (r45 : p50 → p57 → p28)
    (r46 : p11 → p58 → p9)
    (r47 : p4 → p41 → p46)
    (r48 : p7 → p58 → p1)
    (r49 : p3 → p61 → p22)
    (r50 : p52 → p57 → p28)
    (r51 : p20 → p24 → p28)
    (r52 : p23 → p30 → p11)
    (r53 : p32 → p57 → p28)
    (r54 : p44 → p57 → p28)
    (r55 : p34 → p50)
    (r56 : p15 → p59)
    (r57 : p29 → p58 → p3)
    (r58 : p47 → p57 → p28)
    (r59 : p8 → p9 → p10)
    (r60 : p47 → p14)
    (r61 : p1 → p36 → p5)
    (r62 : p39 → p48 → p26)
    (r63 : p22 → p58 → p24)
    (r64 : p12 → p57 → p28)
    (r65 : p31 → p43)
    : p28 := by
  have h0 : p23 := r37 f53 f58
  have h1 : p30 := r1 f53 f58
  have h2 : p11 := r52 h0 h1
  have h3 : p8 := r0 h2 f58
  have h4 : p9 := r46 h2 f58
  have h5 : p10 := r59 h3 h4
  have h6 : p19 := r43 h5 f58
  have h7 : p55 := r22 h5 f58
  have h8 : p7 := r4 h6 h7
  have h9 : p1 := r48 h8 f58
  have h10 : p36 := r25 h8 f58
  have h11 : p5 := r61 h9 h10
  have h12 : p4 := r6 h11 f58
  have h13 : p41 := r12 h11 f58
  have h14 : p46 := r47 h12 h13
  have h15 : p39 := r38 h14 f58
  have h16 : p48 := r33 h14 f58
  have h17 : p26 := r62 h15 h16
  have h18 : p18 := r14 h17 f58
  have h19 : p25 := r18 h17 f58
  have h20 : p29 := r11 h18 h19
  have h21 : p3 := r57 h20 f58
  have h22 : p61 := r19 h20 f58
  have h23 : p22 := r49 h21 h22
  have h24 : p20 := r2 h23 f58
  have h25 : p24 := r63 h23 f58
  have h26 : p28 := r51 h24 h25
  exact h26
