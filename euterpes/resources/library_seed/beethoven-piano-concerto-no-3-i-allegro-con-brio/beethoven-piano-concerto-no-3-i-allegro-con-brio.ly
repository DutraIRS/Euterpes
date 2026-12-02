\version "2.19.46"



 flauti = {
 \set Staff.midiInstrument = "flute"
 \clef treble
 \key c \minor
 \time 4/4
 R1^\markup { \bold "Allegro con brio" } R1 R1 R1 R1 R1 R1 R1 R1
 r4 <ees'' c'''>2\sf <ees'' c'''>4 <aes'' c'''>2 r2 r4 <aes'' f'''>2\sf <aes'' f'''>4
 << { f'''2.( ees'''8 d''') c'''8([ b'']) } \\ { g''2 r2 r4 } >> <b'' d'''>2\sf <b'' d'''>4
 <c''' ees'''>4\staccato <d''' f'''>\ff\staccato <c''' ees'''>\staccato <b'' d'''>\staccato
 << { c'''4 } \\ { c'''4 } >> r4 r2
 R1 R1 << { g''4\p g''4\rest g''4 g''4\rest g''4 g''4\rest g''2\rest } \\ { R1 R1 } >>
 R1 R1 << { bes''4\p g''4\rest bes''4 g''4\rest bes''4\f g''4\rest g''2\rest } \\ { R1 R1 } >> R1
 <ees'' ees'''>2\sf( ~ <ees'' ees'''>8 <d'' d'''>) <d'' d'''>( <c'' c'''>)
 <c'' c'''>8( <bes' bes''>) <bes' bes''>( <aes' aes''>) <aes' aes''>( <g' g''>) <g' g''>( <f' f''>)
 <f' f''>4 r r2 R1 <f'' f'''>2\sf( ~ <f'' f'''>8 <ees'' ees'''>) <ees'' ees'''>( <d'' d'''>)
 <d'' d'''>8( <c'' c'''>) <c'' c'''>( <bes' bes''>) <bes' bes''>( <b' b''>) <c'' c'''>( <aes' aes''>)
 <g' g''>2\ff <bes'! bes''!>2 <des'' des'''>2. <g' g''>4\staccato
 <aes' aes''>2 <c'' c'''> <ees'' ees'''>2. <a' a''>4\staccato
 <bes' bes''>4 r r2 R1 R1 R1 R1 R1 R1 R1 R1
 r4 <f'' d'''>\f\staccato <a'' ees'''>\staccato <a'' ees'''>\staccato
 <bes'' d'''>4\staccato r r <a'' ees'''>\staccato <bes'' d'''>4\staccato r r <a'' ees'''>\staccato
 <bes'' d'''>4\staccato r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 << { g'''2.\p\<( f'''4\!) e'''2\p d'''8( e''' f''' d''') c'''2 g''4. c'''8
 d'''4\staccato( d'''\staccato d'''\staccato dis'''\staccato) dis'''2( e'''4) d'''8\rest c'''8
 f'''2( e'''4) f'''4\rest r2 r4 g'''8\rest f'''8 } \\
 { R1 R1 R1 R1 r2 r4 g''8\rest c'''8 c'''2\sf ~ c'''4 g''8\rest c'''8
 c'''2\sf ~ c'''4 g''8\rest d'''8 } >>
 <c''' e'''>4\staccato <c''' e'''>\staccato <c''' e'''>8( <b'' d'''> <a'' c'''> <b'' d'''>)
 << { d'''4.( dis'''8 e'''4) } \\ { b''2( c'''4) } >> r4
 <c'' c'''>1\p ~ <c'' c'''>1_\markup { \italic "cresc." } ~ <c'' c'''>2(
 <f'' b''>2) <ees'' c'''>4\f\staccato <f'' c'''>\staccato <ees'' c'''>\staccato <d'' b''>\staccato
 <c'' c'''>4 r r2 R1 R1 R1 R1 R1
 <d'' b''>2\f <b'' d'''> <d''' f'''>4.\sf <c''' ees'''>8\staccato
 <b'' d'''>4\staccato <aes'' c'''>\staccato
 <g'' b''>4\staccato <f'' b''>\staccato <ees'' b''>\staccato <d'' b''>\staccato
 <c'' c'''>4\ff <ees'' c'''> r <aes'' f'''> r <g'' ees'''> r <f'' b''> <ees'' c'''> r r2
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 << { b''1\sf( c'''4) ees'''\pp b''4\rest c''' b''4\rest d''' b''4\rest g'' } \\ { R1 R1 R1 } >>
 r4 <c''' ees'''>4_\markup { \italic "cresc." } <c''' ees'''>4 <c''' ees'''>
 <ees''' g'''>2\f <f'' b''>
 <ees'' c'''>2\ff ees''' g'''4.\sf f'''8\staccato ees'''4\staccato d'''\staccato
 c'''4 r8 g'' c'''4 r8 g'' c'''4 r8 d'''8\staccato ees'''4\staccato r8 b''\staccato
 c'''4\staccato r8 d'''8\staccato ees'''4\staccato r8 <d'' b''>\staccato <ees'' c'''>4\staccato r r2
 << { c''4\ff } \\ { c''4 } >> r4 << { c''4 } \\ { c''4 } >> r4
 << { c''2^\fermata } \\ { c''2 } >> r2^\markup { "SOLO." }
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <g'' ees'''>1\ff ~  <g'' ees'''>4 <g'' ees'''> <g'' ees'''> <g'' ees'''> <g'' ees'''> r r2 R1
 <aes' aes''>2\ff\staccato <c'' c'''>\staccato
 <ees'' ees'''>4.\sf <des'' des'''>8\staccato <c'' c'''>4\staccato <bes' bes''>\staccato
 <a' a''>4 r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 r2 r4 r8 <ees'' ees'''>8\p <aes'' ees'''>2\sf( <g'' ees'''>4) r8 <ees'' ees'''>8 <c''' ees'''>2\sf( <bes'' ees'''>4) r
 R1 R1^\markup { "SOLO." } R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 r2 << { r2 ees'''1 ~ ees'''4 c'''4\rest r2 ees'''1 ~ ees'''4 c'''4\rest r2 ees'''1 ~ ees'''4 } \\
 { bes''2_\pp ~ bes''1( c'''4) b'4\rest c'''2 ~ c'''1 ~ c'''4 b'4\rest c'''2 ~ c'''1( bes''4) } >> r4 r2 R1
 R1 R1 R1 R1 \pageBreak R1 R1 R1 R1
 << { ees''4^\markup { \bold "TUTTI" } } \\ { ees''4\f } >> r4 r
 << { c'''4 ~ c'''4. bes''8 aes''\staccato[ g''\staccato f''\staccato bes''\staccato] g''4 } \\
 { c'''4\sf ~ c'''4. bes''8 aes''[ g'' f'' bes''] g''4 } >> <g'' g'''>4 r <ees'' ees'''> r <f'' f'''> r <bes' bes''>
 r4 <ees''' g'''> r <ees''' g'''> r <ees''' f'''> r <d''' f'''> r <d''' ees'''> r <c''' ees'''>
 r4 <c''' d'''> r <bes'' d'''> r <a'' c'''> r <g'' bes''> r <fis'' a''> r <g'' cis'''>
 <fis'' d'''>4\staccato <d'' d'''>2\sf( <c''! c'''!>4) <c'' c'''>\staccato <bes' bes''>2\sf( <a' a''>8 <g' g''>)
 <g' g''>4\staccato <fis' fis''>2\sf( <g' g''>8 <a' a''>) <a' a''>4\staccato <g' g''>2\sf( <a' a''>8 <bes' bes''>)
 <a' a''>4\staccato <d'' d'''>2.\sf ~ <d'' d'''>4 <d'' d'''>2.\sf ~ <d'' d'''>4 <d'' d'''>2.\sf ~
 <d'' d'''>4 <d'' d'''>\sf <d'' d'''> <d'' d'''> <d'' d'''> r r2
 r4 <fis'' a''>\staccato <g'' cis'''>\staccato <g'' cis'''>\staccato <fis'' d'''>\staccato r r <g'' cis'''>\staccato
 <fis'' d'''>4\staccato <g'' bes''>( <fis'' a''>) <g'' cis'''>\staccato
 <fis'' d'''>4 r r2^\markup { "SOLO" } <d'' d'''>4 r r2 <d'' d'''>4 r r2 R1
 << { d'''4\p\staccato r8 a''\staccato d'''4\staccato r8 a''\staccato c'''4\staccato a''4\rest a''2\rest } \\ { R1 R1 } >>
 R1 << { fis'''1 g'''4 r4^\markup { "SOLO." } r2 } \\ { s4\< s8 s8\! s4\> s8 s8\! s1 } >> R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 << { aes''2\p( ees''' ges'''4) g''4\rest f''2\rest aes''2( des''' f'''4) g''4\rest f''2\rest
 aes''2( ees''' ges'''4) g''4\rest f''2\rest } \\ { R1 R1 R1 R1 R1 R1 } >> R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <c'' c'''>2\ff <ees'' ees'''> <g'' g'''>4.\sf <f'' f'''>8\staccato <ees'' ees'''>4\staccato <d'' d'''>\staccato
 <c'' c'''>4\staccato r8 <g' g''>\staccato <c'' c'''>4\staccato r8 <g' g''>\staccato
 <c'' c'''>4\staccato r4 r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 << { a''8\rest g'''8\staccato\p g'''\staccato g'''\staccato g''' g''' g''' f'''
 f'''8( ees''') ees'''\staccato ees'''\staccato ees'''\staccato ees'''\staccato d'''\staccato c'''\staccato
 c'''8( b'') b''\staccato b''\staccato b''\staccato b''\staccato c'''\staccato d'''\staccato
 d'''( c''') c'''\staccato c'''\staccato c'''\staccato c'''\staccato d'''\staccato ees'''\staccato
 d'''4 c'''8\rest d'''8\pp ees'''4 c'''8\rest ees''' d'''4 c'''8\rest d'''8 ees'''4 c'''8\rest ees''' d'''4 c'''4\rest a''2\rest }
 \\ { R1 R1 R1 R1 R1 R1 R1 } >> R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 << { f''2\rest b''4\rest^\markup { "TUTTI." } g''4\p e'''2( d'''8 e''' f''' d''') c'''2 g''4. c'''8
 d'''4\staccato( d'''\staccato d'''\staccato dis'''\staccato) dis'''2( e'''4) c'''8\rest c'''8 } \\
 { R1 R1 R1 R1 a'2\rest a'4\rest r8 c'''8\p } >> <c''' f'''>2\sf( <c''' e'''>4) r8 c'''8
 << { f'''2\rest f'''4\rest f'''8\rest f'''8 } \\ { c'''2\sf ~ c'''4 r8 d'''8 } >>
 <c''' e'''>4\staccato\f <c''' e'''>\staccato <c''' e'''>8( <b'' d'''> <a'' c'''> <b'' d'''>)
 << { d'''4.( dis'''8 e'''4) } \\ { b''2( c'''4) } >> r4 R1^\markup { "SOLO." } R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 r2 r4 r8 <b'' d'''>8\staccato\p <c''' e'''>4\staccato r4 r r8 <b'' d'''>8\staccato
 <c''' e'''>4\staccato r8 <b'' d'''>\staccato <a'' c'''>4\staccato r8 <g'' bes''>8\staccato
 <f'' a''>4\staccato r8 <e'' g''>\staccato <d'' f''>4\staccato r8 <e'' g''>\staccato <d'' f''>4\staccato r r2 R1 R1
 << { c'''1\pp ~ c'''4 a''4\rest g''2\rest } \\ { R1 R1 } >> c'''1( <a'' ees'''!>1\pp) ~ <a'' ees'''>4
 <a'' ees'''!>4\staccato( <a'' ees'''>\staccato <a'' ees'''>\staccato) <g'' e'''>4 r4 r2 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <e'' c'''>4\f^\markup { \bold "TUTTI." } r4 r2 R1 R1 R1 R1 R1
 <d'' b''>2\f <b'' d'''> <d''' f'''>4.\sf <c''' ees'''>8\staccato <b'' d'''>4\staccato <aes''! c'''>\staccato
 <g'' b''>4\staccato <f'' b''>\staccato <ees'' b''>\staccato <d'' b''>\staccato <c'' c'''>4
 << { c'''2 c'''4 ~ c''' c'''2 c'''4 ~ c''' } \\ { c'''2\ff c'''4 ~ c''' c'''2 c'''4 ~ c''' } >>
 <c''' ees'''>2 <c''' ees'''>4 ~ <c''' ees'''> <c''' ees'''>2 <c''' ees'''>4 ~ <c''' ees'''>2\sf^\fermata r2^\fermata
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <c''' ees'''>1\ff^\markup { "TUTTI." }( <d''' f'''>2) <b'' d'''>
 << { c'''4 } \\ { c'''4 } >> r4 << { c'''4^\staccato } \\ { c'''4 } >> r4 r2 <c''' ees'''>4\staccato r r2 <c'' c'''>4 r
 <g'' g'''>4 r <ees'' ees'''> r <c'' c'''> r r r8 r16 << { c''16 c''4 } \\ { c''16\ff c''4 } >> r4 r r8 r16
 << { c''16 c''1^\fermata } \\ { c''16 c''1 } >> \bar "|."
}


 oboi = {
 \set Staff.midiInstrument = "oboe"
 \clef treble
 \key c \minor
 \time 4/4
 R1 R1 R1 R1 << { d''2^\p f'' } \\ { r2 b'\p } >>
 <b' aes''>4.\sf <c'' g''>8\staccato <b' f''>4\staccato <c'' ees''>\staccato
 <b' d''>4\staccato r8 <c'' ees''>8\staccato <b' d''>4\staccato r8 <c'' ees''>8\staccato
 <b' d''>4\staccato r4 r2 R1 r4 <c'' ees''>2\sf <c'' ees''>4 <c'' aes''>2 r2
 r4 <f'' aes''>2\sf <f'' aes''>4 <f'' g''>2 r2 r4 <d'' b''>2\sf <d'' b''>4
 <ees'' c'''>4\staccato <d'' f''>\ff\staccato <c'' ees''>\staccato <b' d''>\staccato
 << { c''4 } \\ { c''4 } >> r r2
 R1 R1 <b' d''>4\p r <b' d''> r <c'' ees''> r r2 R1 R1 <d'' f''>4\p r <d'' f''> r <ees'' g''>\f r r2
 R1 R1 R1 << { f''2\staccato aes''\staccato c'''4. bes''8\staccato aes''4\staccato g''\staccato } \\
 { aes'2 r2 R1 } >> <bes' f''>1\sf ~ <bes' f''>4 <bes' f''> <bes' f''> <bes' f''>
 <bes' g''>1\ff ~ <bes' g''>4 <bes' g''> <bes' g''> <bes' g''>
 << { aes''1( a''2.) a''4 bes''4 } \\ { ees''1 ~
 ees''4( ges'' f'' ees'' d'') } >> r4 r2 R1 R1 R1 R1 R1 R1 R1 R1
 r4 <d'' f''>\f\staccato <ees'' a''>\staccato <ees'' a''>\staccato
 <d'' bes''>4\staccato r r <ees'' a''>\staccato <d'' bes''>4\staccato r r <ees'' a''>\staccato
 <d'' bes''>4\staccato r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 << { e''2 d''8( e'' f'' d'') c''2 g'4. c''8 } \\ { c''2\p b' g' g'4. g'8 } >>
 <b' d''>4\staccato( <b' d''>4\staccato <b' d''>4\staccato <b' dis''>4\staccato)
 <b' dis''>2\staccato( <c'' e''>4)
 << { r8 c''8 f''2( e''4) r8 c'' a''2( g''4) r8 f'' } \\ { r4 c''2\sf ~ c''4 r4 a'2\sf( g'4) r8 d''8 } >>
 <c'' e''>4\staccato <c'' e''>4\staccato <c'' e''>8( <b' d''> <a' c''> <b' d''>)
 << { d''4.( dis''8 e''4) } \\ { b'2( c''4) } >> r4
 << { f''2( ees''! aes''! g'') fis''( f'') } \\ { c''1\p ~ c''1_\markup { \italic "cresc." } ~ c''2 b' } >>
 <c'' ees''>4\f\staccato <d'' f''>\staccato <c'' ees''>\staccato <b' d''>\staccato
 << { c''4 } \\ { c''4 } >> r4 r2 R1 R1 R1 R1 R1 R1 R1
 r4 <f'' aes''>\f\staccato <ees'' g''>\staccato <d'' f''>\staccato
 <c'' ees''>4\ff <c'' c'''> r <c'' aes''> r <c'' g''> r <b' g''>
 <c'' g''>4 << { \slurDown g''4\staccato^\p( g''\staccato^\markup { \italic "con espress." }
 g''\staccato) g''2 \slurUp f''4.( ees''8) d''4 d''4\rest d''2\rest } \\
 { f'4\rest f'2\rest R1 R1 } >> R1
 << { g''4\rest\p g''4\staccato( g''\staccato g''\staccato) g''2 f''4.( ees''8)
 c'''2_\markup { \italic "cresc." } bes''4.( aes''8) aes''1\p ~ aes''1 ~
 aes''1_\markup { \italic "cresc." } g''1 fis''2( f'')
 e''4( ees'' d'' g'') c'' d''4\rest d''2\rest
 aes''4. g''8\staccato f''\staccato ees''\staccato d''\staccato g''\staccato
 ees''4 ees''^\pp f''4\rest c'' f''4\rest d'' f''4\rest g' } \\
 { R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 b'1\sf c''4 f'4\rest f'2\rest R1 } >>
 r4 <ees'' c'''>4_\markup { \italic "cresc." } <ees'' c'''> <ees'' c'''> <ees'' c'''>2\f <d'' b''>
 << { c''2 ees'' g''4. f''8\staccato ees''4\staccato d''\staccato c''4 } \\
 { c''2\ff ees'' g''4.\sf f''8 ees''4 d'' c''4 } >> r8 << { g'8 c''4 } \\ { g'8 c''4 } >> r8
 << { g'8 c''4 } \\ { g'8 c''4 } >> r8 <d'' b''>8\staccato <ees'' c'''>4\staccato r8 <b' g''>8\staccato
 <c'' g''>4\staccato r8 <d'' b''>8\staccato <ees'' c'''>4\staccato r8 <b' g''>8\staccato
 <c'' g''>4\staccato r4 r2 << { c''4 } \\ { c''4\ff } >> r4 << { c''4 } \\ { c''4 } >> r4
 << { c''2^\fermata } \\ { c''2 } >> r2
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1R1 R1 R1 R1 R1 R1 R1
 <g' ees''>1\ff ~  <g' ees''>4 <g' ees''> <g' ees''> <g' ees''> <g' ees''> r r2 R1
 <ees'' aes''>1\ff ~ <ees'' aes''>4 <ees'' aes''> <ees'' aes''> << { ees''4 } \\ { ees''4 } >>
 <ees'' ges''>4 r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 << { a''4\rest_\p bes''\staccato( bes''\staccato bes''\staccato)
 bes''2\< aes''4.\!\>( g''8\!) f''4 a''4\rest r2 } \\ { R1 R1 R1 } >> R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1
 r4 <bes' f''>4\staccato\pp( <bes' f''>\staccato <bes' f''>\staccato) <bes' ees''>1 ~ <bes' ees''>
 <c'' ees''>1 ~ <c'' ees''>1 <c'' ges''>1 ~ <c'' ges''>1 <bes' g''!>4 r r2 R1
 R1 R1 R1 R1 R1 R1 R1 R1
 << { ees''4 f''\rest f''\rest c'''4\sf ~ c'''4. bes''8\staccato
 aes''\staccato g''\staccato f''\staccato bes''\staccato g''4 } \\ { g'4\f g'\rest g'2\rest bes'1 ees''4 } >> r4 r2 R1
 r4 <ees'' g''> r <ees'' g''> r <ees'' f''> r <d'' f''> r <d'' ees''> r <c'' ees''>
 r4 <c'' a''> r <bes' g''> r <c'' a''> r <bes' g''> r <a' fis''> r <cis'' g''> <d'' fis''>\staccato r r2 R1 R1 R1
 r4 <d' d''>2.\sf ~ <d' d''>4 <d' d''>2.\sf ~ <d' d''>4 <d' d''>2.\sf ~ <d' d''>4 <d' d''>\sf <d' d''> <d' d''>
 <d' d''>4 <fis'' a''>( <g'' bes''>2\sf) <fis'' a''>4 r r2 r4 <g'' bes''>\sf( <fis'' a''>) <cis'' g''>\staccato
 <d'' fis''>4\staccato <g'' bes''>\sf( <fis'' a''>) <cis'' g''>\staccato
 <d'' fis''>4 r r2 << { d''4 } \\ { d''4 } >> r r2 << { d''4 } \\ { d''4 } >> r4 r2 R1
 << { d''4\p\staccato d'8\rest a'\staccato d''4\staccato d''8\rest a'\staccato c''4\staccato c''4\rest c''2\rest } \\
 { R1 R1 } >> << { fis''1 ~ fis''1 } \\ { s4\< s4 s4 s8 s8\! s8\> s8 s4 s4 s4\! } >> g''4 r r2 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 << { e''2\p( g'') bes''4. aes''8\staccato g''4\staccato f''\staccato
 e''4\staccato( e''\staccato e''\staccato e''\staccato) f''4 r4 r2 } \\ { R1 R1 R1 R1 } >> R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 << { aes''1\p g''1 ~ g''1 f''2( ees'') d''4 g''( fis'' f'') } \\
 { R1 R1 R1 R1 f'4\rest b'( c'' d'') } >> <c'' e''>2_\markup { \italic "cresc." }( <c'' ees''>)
 <b' d''>4 <b' g''>\p( <c'' fis''> <d'' f''>) <c'' e''>2_\markup { \italic "cresc." }( <c'' ees''>) <b' d''>4 r r2
 r2 << { g''2 ~ g''2( f''4) } \\ { b'2( c''2.) } >> r4 R1 R1
 << { f''2\rest f''2\<( ges''2\!\> f''4\!) f''4\rest d''2\rest f''2\<( aes''\!\> g''\!) ~ g''1 ~ g''1 f''1 ees''1 d''1 } \\
 { R1 R1 R1 R1 R1 R1_\markup { \italic "decresc." } R1 R1 R1 } >>
 << { c''2 ees'' g''4. f''8\staccato ees''4\staccato d''\staccato c''\staccato } \\ { c''2\ff ees'' g''4.\sf f''8 ees''4 d'' c'' } >> r8
 << { g'8\staccato c''4\staccato } \\ { g'8 c''4 } >> r8 << { g'8\staccato c''4\staccato } \\ { g'8 c''4 } >> r4 r2
 <b' d''>2\ff <d'' f''> <f'' aes''>4.\sf <ees'' g''>8\staccato <d'' f''>4\staccato <c'' ees''>\staccato
 <b' d''>4\staccato r8 <c'' ees''>\p\staccato <b' d''>4\staccato r8 <c'' ees''>\staccato <b' d''>4\staccato r r2
 R1 R1^\markup { "SOLO" }
 << { a''4\staccato a''8\rest bes''\staccato a''4\staccato a''8\rest bes''\staccato a''4\staccato a''4\rest a''2\rest }  \\ { R1 R1 } >>
 R1 R1 R1 R1 R1
 R1 R1 R1 R1 << { g''8\rest g''8\staccato\p g''\staccato g''\staccato g'' g'' g'' f''
 f''8( ees'') ees''\staccato ees''\staccato ees''\staccato ees''\staccato d''\staccato c''\staccato
 c''8( b') b'\staccato b'\staccato b'\staccato b'\staccato c''\staccato d''\staccato
 d''( c'') c''\staccato c''\staccato c''\staccato c''\staccato d''\staccato ees''\staccato } \\ { R1 R1 R1 R1 } >>
 <b' d''>4 r8 <b' d''>\pp <c'' ees''>4 r8 <c'' ees''> <b' d''>4 r8 <b' d''> <c'' ees''>4 r8 <c'' ees''> <b' d''>4 r r2
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 << { e''2( d''8 e'' f'' d'') c''2 g'4. c''8 } \\ { c''2\p b' g' g'4. g'8 } >>
 <b' d''>4\staccato( <b' d''>\staccato <b' d''>\staccato <b' dis''>\staccato) <b' dis''>2( <c'' e''>4) r8 c''8
 <c'' f''>2\sf( <c'' e''>4) r8 c''8 <a' a''>2\sf( <g' g''>4) r8 <d'' f''>8
 <c'' e''>4\f\staccato <c'' e''>\staccato <c'' e''>8( <b' d''> <a' c''> <b' d''>) << { d''4.( dis''8 e''4) } \\ { b'2( c''4) } >> r4
 R1 R1 R1 R1 R1 R1 r4 <c'' g''>\staccato\p( <c'' g''>\staccato <c'' g''>\staccato)
 <c'' g''>2\< <b' f''>4.\!\>( <c'' e''>8\!) <a' d''>4\p r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 r2 r4 r8 <b' d''>8\staccato\p <c'' e''>4\staccato r4 r r8 <b' d''>\staccato <c'' e''>4\staccato r r2 R1 R1
 r4 <b' g''>\pp\staccato( <b' g''>\staccato <b' g''>\staccato)
 <c'' g''>1 ~ <c'' g''>4 <c'' g''>4\staccato( <c'' g''>\staccato <c'' g''>\staccato)
 <c'' a''>1 ~ <c'' a''>4 <c'' a''>4\staccato( <c'' a''>\staccato <c'' a''>\staccato)
 <c'' ees''!>1 ~ <c'' ees''>4 <c'' ees''!>4\staccato( <c'' ees''>\staccato <c'' ees''>\staccato) <c'' e''>4 r r2 R1
 R1 R1 R1 R1 R1 R1 <b' f''>1\p\< ~ <b' f''>1\!\> <c'' e''>4\f r r2 R1 R1 R1 R1 R1 R1 R1
 r4 <f'' aes''>4\staccato <ees'' g''>4\staccato <d'' f''>4\staccato
 <c'' ees''>2\ff <fis' fis''> <g' g''> <a' a''> <g' g''> <fis' fis''> <g' g''> <a' a''> <g' g''>2\sf^\fermata r2^\fermata
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <ees'' c'''>1\ff( <f'' d'''>2) <d'' b''> <ees'' c'''>4 r <c'' ees''>\staccato r
 r2 <ees'' c'''>4\staccato r r2 << { c''4 } \\ { c''4 } >> r4 << { g''4 } \\ { g''4 } >> r4 << { ees''4 } \\ { ees''4 } >> r4
 << { c''4 } \\ { c''4 } >> r4 r r8 r16 << { c''16 c''4 } \\ { c''16\ff c''4 } >> r4 r r8 r16
 << { c''16 c''1^\fermata } \\ { c''16 c''1 } >> \bar "|."
}


 clarinetti = {
 \set Staff.midiInstrument = "clarinet"
 \clef treble
 \key f \major
 \time 4/4
 R1 R1 R1 R1 R1 R1 R1 R1 R1 r4 <f' d''>2\sf <f' d''>4 <bes' d''>2 r2
 r4 <bes' g''>2\sf <bes' g''>4 <a' g''>2 r2 r4 <cis'' e''>2\sf <cis'' e''>4
 <d'' f''>4\staccato <bes' g''>4\ff\staccato <a' f''>\staccato <cis'' e''>\staccato <f' d''>4 r4 r2
 R1 R1 R1 R1 R1 R1 <e' g'>4\p r <e' g'> r <f' a'>\f r r2
 R1 <a' f''>1\sf ~ <a' f''>4 <a' f''> <a' f''> <a' f''>
 << { g''2\staccato bes'\staccato d''4. c''8\staccato bes'4\staccato a'\staccato } \\
 { bes'2 bes' d''4. c''8 bes'4 a'4 } >>
 <g' bes'>1\sf ~ <g' bes'>4 <g' bes'> <g' bes'> <g' bes'>
 << { a'2 c'' ees''2. a'4 bes'2 d'' f''2. b'4 c'' } \\
 { a'2\ff c'' ees''2. a'4 bes'2 d'' f''2. b'4 c'' } >> r4 r2 R1 R1 R1
 r4 <c'' c'''>2.\sf ~ <c'' c'''>4 <c'' c'''>2.\sf ~ <c'' c'''>4 <c'' c'''>2.\sf ~
 <c'' c'''>4 <c'' c'''>\sf <c'' c'''> <c'' c'''> <c'' c'''> r r2 R1
 r4 <f'' aes''>4\sf( <e'' g''>) <b' f''>\staccato
 <c'' e''>4\staccato <f'' aes''>4\sf( <e'' g''>) <f'' b''>\staccato
 <e'' c'''>1\fp( <f'' b''>2 <g'' bes''>)
 <c'' a''>2 << { g''8( a'' bes'' g'') f''2 c''4. } \\ { bes'2 a'2 ~ a'4. } >> <a' f''>8
 <e'' g''>4\staccato( <e'' g''>\staccato <e'' g''>\staccato <e'' gis''>\staccato)
 <e'' gis''>2( <f'' a''>4) r8 f'' \tieDown <f'' bes''>2( ~ <f'' a''>4) r8 f''
 <f'' d'''>2( ~ <f'' c'''>8) r8 <fis'' c'''>4( <g'' b''> <e'' bes''> <f''! a''> <d'' d'''>)
 <a' f''>2( <g' e''>8) <bes' d''>( <a' c''> <g' bes'>) <f' a'>4 r r2 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1
 << { d''1 ~ d''1 ~ d''2 cis'' } \\
 { g'2\p( f' bes' a'_\markup { \italic "cresc."}) gis'( g') } >>
 <f' d''>4\f\staccato <g' e''>\staccato <f' d''>\staccato <e' cis''>\staccato <d' d''>4 r r2
 R1 R1 R1 R1 R1
 <e' cis''>2\f <cis'' e''> <e'' g''>4.\sf <d'' f''>8\staccato <cis'' e''>4\staccato <bes'! d''>\staccato
 <a' cis''>4\staccato <g' bes'>\staccato <f' a'>\staccato <e' g'>\staccato
 <d' f'>4\ff <f' d''> r <g' bes'> r <f' a'> r <d' cis''>
 <f' d''>4 <a' d''>\p\staccato( <a' d''>\staccato_\markup { \italic "con espress." }
 <a' d''>\staccato) <a' d''>2 <a' cis''>4.( <a' d''>8) <g' bes'>4 r r2 R1
 r4 <a' d''>4\p\staccato( <a' d''>\staccato <a' d''>\staccato) <a' d''>2 <a' cis''>4.( <a' d''>8)
 <d'' g''>2_\markup { \italic "cresc." } <d'' fis''>4.( <d'' g''>8) <cis'' e''>4\p r r2
 <cis'' e''>2 <d'' f''>4.( <e'' g''>8) <e'' g''>1_\markup { \italic "cresc." } <ees'' fis''>
 << { d''1 ~ d''2\p( cis''2) d''4 e''4\rest e''2\rest
 bes'4.\sf a'8\staccato g'\staccato f'\staccato e'\staccato a'\staccato
 f'4 d''4\rest d''\pp d''4\rest e''4 d''4\rest a'4 d''4\rest } \\
 { d''4 r4 r2 R1 R1 R1 R1 R1 } >> r4 <f' d''>4_\markup { \italic "cresc." }
 <f' d''> <f' d''> <f' d''>2\f <e' cis''>
 <d' d''>2\ff <f' f''> <a' a''>4.\sf <g' g''>8\staccato <f' f''>4\staccato <e' e''>\staccato
 <d' d''>4 r8 << { a'8 d''4 } \\ { a'8 d''4 } >> r8 << { a'8 d''4 } \\ { a'8 d''4 } >> r8
 << { e''8\staccato f''4\staccato } \\ { cis''8 d''4 } >> r8
 << { cis''8\staccato d''4\staccato } \\ { cis''8 d''4 } >> r8
 << { e''8\staccato f''4\staccato } \\ { cis''8 d''4 } >> r8
 << { cis''8\staccato d''4\staccato } \\ { e'8 f'4 } >> r4 r2 <d' d''>4\ff r <d' d''> r
 <d' d''>2^\fermata r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 <f' f''>2\ff\staccato <a' a''>2\staccato
 <c'' c'''>4.\sf <bes' bes''>8\staccato <a' a''>4\staccato <g' g''>4\staccato <f' f''>4 r r2 R1
 << { bes'2\staccato d''\staccato f''4.\staccato ees''8\staccato d''4\staccato c''\staccato b'4 } \\
 { bes'2\ff d'' f''4.\sf ees''8 d''4 c'' b'4   } >> r4 r2 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 << { r2 r4 c''4\p^\markup { "TUTTI" } a''2( g''8 a'' bes'' g'') f''2 c''4. } \\ { R1 c''2_\p bes' a' a'4. } >>
 <a' f''>8 <e'' g''>4\staccato( <e'' g''>\staccato <e'' g''>\staccato <e'' gis''>\staccato)
 <e'' gis''>2( <f'' a''>4) r R1 r2 r4 r8 <g'' bes''>8
 <f'' a''>4\f\staccato <f'' a''>\staccato <f'' a''>8( <e'' g''> <d'' f''> <e'' g''>)
 << { g''4.( gis''8 a''4) } \\ { e''2( f''4) } >> r4 R1 R1
 R1 R1 R1 R1 r4 <c'' f''>\staccato( <c'' f''>\staccato <c'' f''>\staccato) <c'' f''>2 <c'' e''>4.( <c'' f''>8)
 <bes' d''>4 r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 << { r2 a''4\rest a''8\rest bes''8\staccato\p a''4\staccato a''4\rest a''4\rest a''8\rest bes''8\staccato
 a''4\staccato a''8\rest g''8\staccato f''4\staccato f''8\rest ees''8\staccato
 d''4\staccato e''8\rest c''8\staccato bes'4\staccato e''8\rest c''8\staccato bes'4\staccato f''4\rest r2 }
 \\ { R1 R1 R1 R1 R1 } >> R1 R1 R1 R1 R1 R1 R1 R1 R1
 <a' f''>2\p <f'' a''> <a'' c'''>4.\sf <g'' bes''>8\staccato <f'' a''>4\staccato <c'' g''>\staccato
 <a' f''>4\staccato r8 <c'' g''>\staccato <a' f''>4\staccato r8 <c'' g''>\staccato <a' f''>4\staccato r r2
 R1 R1 << { <bes' e''>1\p ~ <bes' e''> } \\ { s4 s4\< s2 s4\!\> s2 s4\! } >>
 <a' f''>4\f r r << { d''4 ~ d''4. c''8\staccato bes'\staccato a'\staccato g'\staccato c''\staccato
 a'4 a''4 g''\rest f'' f''\rest g'' f''\rest c'' g''2\rest f''2 ~ f''2 e'' a'4 } \\
 { d''4 ~ d''4. c''8 bes' a' g' c'' a'4 f'\rest f'2\rest R1 g'2\rest f''2 d'' e'' a'4  } >> r4 r2 <b' d''>2 <a' c''> R1 R1
 r4 <e' e''>2.\sf ~ <e' e''>4 <e' e''>2.\sf ~ <e' e''>4 <e' e''>2.\sf ~ <e' e''>4 <e' e''>2.\sf ~ <e' e''>4 r r2 R1 R1
 R1 R1 R1 R1 R1
 <e' e''>4 r r2 <e' e''>4 r r2 <e' e''>4 r r2 R1 R1 R1
 << { f''1 e''1 ~ e''4 } \\ { s4\< s4 s4 s8 s8\! s8\> s8 s4 s4 s4\! s4 } >> r4 r2 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 << { a'2\p( c'' ~ c''4 ees''4 d'' c'') bes'4 r r2 } \\ { R1 R1 R1 } >> R1
 R1 R1 R1 R1 R1 R1
 << { g'2\p( bes' d'' g'') aes''4 g''4\rest f''2\rest } \\ { R1 R1 R1 } >> r4 <bes' aes''>2 <bes' aes''>4
 <bes' g''>4 r4 r2 r4 <bes' g''>2 <bes' g''>4 <bes' aes''>4 r r2 r4 <bes' aes''>2 <bes' aes''>4
 r4 <bes' g''>2 <bes' g''>4 r4 <a' g''>2 <a' g''>4 r4 <a' f''>2 <a' f''>4 r4 <bes' ees''> r <b' d''>
 << { cis''4 } \\ { cis''4 } >> r4 r2 R1 R1 R1 R1 R1 R1
 << { f''2\rest g''2\<( aes''2\!\> g''4\! f''4\rest) } \\ { R1 R1 } >> R1 R1 R1
 << { f''2\rest g''2( fis'' g'') ~ g''2 f''! ~ f'' e'' ~ e'' d'' ~ d'' cis'' } \\
 { R1 R1 R1_\markup { \italic "decresc." } R1 R1 R1 } >>
 <d' d''>2\ff <f' f''> <a' a''>4.\sf <g' g''>8\staccato <f' f''>4\staccato <e' e''>\staccato <d' d''>\staccato r8
 << { a'8\staccato d''4\staccato } \\ { a'8 d''4 } >> r8 << { a'8\staccato d''4\staccato } \\ { a'8 d''4 } >> r4 r2
 << { e'2 g' bes'4. a'8\staccato g'4\staccato f'\staccato e'\staccato } \\ { e'2\ff g' bes'4.\sf a'8 g'4 f' e' } >> r4 r2 R1
 R1 R1 <d'' f''>4\p\staccato r8 <d'' f''>\staccato <d'' f''>4\staccato r8 <d'' f''>\staccato <d'' f''>4\staccato r r2
 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 <d' d''>4\f r r2 R1 R1 R1 R1 R1
 <e' cis''>2\f <cis'' e''> <e'' g''>4. <d'' f''>8\staccato <cis'' e''>4\staccato <bes' d''>\staccato
 <a' cis''>4\staccato <g' bes'>\staccato <f' a'>\staccato <e' g'>\staccato
 <d' f'>4\ff <d'' f''>2 <d'' f''>4 ~ <d'' f''> <d'' f''>2 <d'' f''>4 ~ <d'' f''>
 <d'' f''>2 <d'' f''>4 ~ <d'' f''> <d'' f''>2 <d'' f''>4 ~ <d'' f''>2\sf^\fermata r2^\fermata
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <d'' f''>1\ff( <e'' g''>2) <cis'' e''> <f' d''>4 r <f' d''>\staccato r
 r2 <d'' f''>4\staccato r r2 <d' d''>4 r <a' a''>4 r <f' f''> r
 <f' d''>4 r r r8 r16 << { d''16 d''4 } \\ { d''16\ff d''4 } >> r4 r r8 r16 << { d''16 d''1^\fermata } \\ { d''16 d''1 } >>
 \bar "|."
}


 fagotti = {
 \set Staff.midiInstrument = "bassoon"
 \clef bass
 \key c \minor
 \time 4/4
 R1 R1 R1 R1 <g b>2\p <g d'> <g f'>4.\sf <g ees'>8\staccato <g d'>4\staccato <g c'>\staccato
 << { g'4\staccato g'8\rest fis'\staccato g'4\staccato g'8\rest fis'\staccato g'4\staccato } \\
 { g4 r g r g } >> r4 r2
 <c c'>1\p ~ <c c'>4 <aes c'>2\sf <aes c'>4 <f f'>1 ~ <f f'>4 <des' f'>2\sf <des' f'>4 <d'! f'>2 r2
 r4 <g g'>2\sf <f f'>4 <ees ees'>4\staccato <f f'>\ff\staccato <g g'>\staccato <g, g>\staccato
 <c c'>4 r r2 R1 R1 <b d'>4\p r <b d'> r <c' ees'> r r2
 R1 R1 <bes, bes>4\p r <bes, bes> r <ees ees'>\f r r2
 R1 <g bes>1\sf ~ <g bes>4 <g bes> <g bes> <g bes> <aes c'> r r2
 << { R1 f'2 ~ f'8( ees') ees'( d') d'8( c') c'( bes) bes( b c' aes)
 g4\ff r r2 \stemUp a'4\rest ees' ees' ees' ees'1 ~ ees'4
 ges'( f' ees' d'!) bes,( c d) } \\
 { ees8 ees ees ees ees ees ees ees d\sf d d d d d d d d d d d d d d d
 \stemDown \tieUp des'1 ~ des'4 des' des' des' c'1( ces'1) bes4 bes,\sf c d } >>
 ees4\staccato ees\sf( f ges) f\staccato f\sf( bes aes) aes\staccato
 ges\sf( f ees) d\staccato bes,\sf( c d)
 ees4\staccato ees\sf( f ges) f\staccato f\sf( bes aes) aes\staccato ges\sf( f ees)
 r4 <d' f'>( <ees' ges'>2\sf) <d' f'>4
 << { bes,4\staccato ces\staccato ces\staccato bes,\staccato } \\
 { bes,4\f\staccato ces\staccato ces\staccato bes,\staccato } >>
 <ees' ges'>4\sf( <d' f'>) <ces' ees'>\staccato <bes d'>\staccato
 <ees' ges'>4\sf( <d' f'>) <ces' ees'>\staccato <bes d'>\staccato r4
 \slurUp <bes d'>2\p( <c'! ees'> <d' f'>) <ees' g'>4 r r2 R1
 r4 <d' f'>\staccato( <d' f'>\staccato <d' fis'>\staccato) <d' fis'>2( <ees' g'>4) r R1
 r2 r4 << { g'4( f'!) f'( ees' f') ees'2( d'4) } \\ { c'4 ~ c'4 bes2 c'4 bes2. } >> r4
 R1 << { ees'2\pp d'8( ees' f' d')
 c'4\staccato( d'\staccato ees'\staccato fis'\staccato) g'2.( f'4) }
 \\ { R1 R1 r4 f'!4\<( e' d'\!) } >>
 <c' e'>2\p <b f'> <c' e'>2. <g c'>4 <b d'>\staccato( <b d'>\staccato <b d'>\staccato <b dis'>\staccato)
 <b dis'>2\staccato( <c' e'>4)
 << { f'8\rest c' f'2( e'4) r8 c'8 } \\ { bes!4 a2\sf( g4) r4 } >> <f c'>2\sf( <e c'>4) r8 <d' f'>
 <c' e'>4\staccato <c' e'>4\staccato <c' e'>8( <b d'> <a c'> <b d'>)
 << { d'4.( dis'8 e'4) } \\ { b2( c'4) } >> r4
 aes!4\p\staccato aes,!\staccato g,\staccato g\staccato
 f\staccato f'\staccato ees!\staccato ees'!\staccato
 <a c'>2( <b d'>_\markup { \large \italic "cresc."})
 << { c'4\staccato f\staccato g\staccato g,\staccato } \\ { c'4\f f g g, } >>
 <c c'>2\fp <e e'> <g g'>4. <f f'>8 <e e'>4\staccato <des des'>\staccato
 <c c'>4\staccato <bes, bes>\staccato <aes,! aes!>\staccato <g, g>\staccato <f, f> r r2 R1 R1
 <g b>2\f <b d'> <d' f'>4.\sf <c' ees'>8\staccato <b d'>4\staccato <aes! c'>\staccato
 <g b>4\staccato <f aes>\staccato <ees g>\staccato <d f>\staccato
 <c ees>4\ff <aes c'> r <f f'> r <g g'> r <g, g> <c c'>
 << { ees'4\staccato^\p( ees'\staccato^\markup { \italic "con espress." } ees'\staccato)
 ees'2 d'4.( c'8) f'4 c'4\rest c'2\rest R1 e'4\rest ees'4\staccato^\p( ees'\staccato ees'\staccato)
 ees'2 d'4.( c'8) } \\
 { c4\rest c2\rest R1 c2\rest f4\p c4\rest g4 c4\rest g,4 c4\rest c4 c4\rest c2\rest R1 } >>
 <aes aes'>2_\markup { \large \italic "cresc." } <g g'>4.( <f f'>8) <f f'>4\p r r2
 <b d'>2 <c' ees'>4.( <d' f'>8) <f' d'>1_\markup { \italic "cresc." } <des' e'>1
 << { c'1 ~ c'2 b2 } \\ { c'8 a8\staccato c'4\staccato r8 aes\staccato c'4\staccato
 r8_\p g8\staccato c'4\staccato r8 g,8\staccato g4\staccato } >>
 <c c'>4 r4 r2 <d' f'>1\sf <c' ees'>4 r <aes c'>\pp r <f d'> r << { g4 } \\ { g4 } >> r4
 r4 <c' ees'>_\markup { \italic "cresc." } <c' ees'> <c' ees'> <ees' g'>2\f <b d'>
 <c c'>2\ff <ees ees'> <g g'>4.\sf <f f'>8 <ees ees'>4 <d d'>
 <c c'>4 r8 <g, g> <c c'>4 r8 <g, g> <c c'>4 r8 <b d'>\staccato <c' ees'>4\staccato r8 <d b>\staccato
 <ees c'>4\staccato r8 <g, g>\staccato <c c'>4\staccato r8 <g, g>\staccato <c c'>4\staccato r r2
 <c, c>4\ff r <c, c> r
 <c, c>2^\fermata r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <ees g>1\ff ~ <ees g>4 <ees g> <ees g> <ees g> <ees g> r r2 R1
 <c' ees'>1\ff ~ <c' ees'>4 <c' ees'> <c' ees'> <c' ees'> <ces' ees'> r r2 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 r4 <d' f'>4\p\staccato( <d' f'>\staccato <d' fis'>\staccato) <d' fis'>2( <ees' g'>4) r R1
 r2 r4 r8 << { c'8 bes4 bes, bes, bes, ees bes, ees } \\ { aes8 bes4_\f bes, bes, bes, ees bes, ees } >> r4 R1 R1
 R1 R1 R1 R1<< { d'4\rest_\p g'\staccato( g'\staccato g'\staccato)
 g'2\< f'4.\!\>( ees'8\!) aes4 c'4\rest r2 } \\ { R1 R1 R1 } >> R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 << { r2 c'4\rest c'8\rest f'8\staccato\p ees'4\staccato c'4\rest c'4\rest c'8\rest f'8\staccato
 ees'4\staccato c'8\rest d'8\staccato c'4\staccato c'8\rest bes8\staccato
 aes4\staccato a8\rest g8\staccato f4\staccato a8\rest g8\staccato f4\staccato a4\rest r2 } \\ { R1 R1 R1 R1 R1 } >>
 r4 <aes d'>\staccato\pp( <aes d'>\staccato <aes d'>\staccato)
 << { ees'1 g'2 ees'2 } \\ { g1 ~ g1 } >> <aes c'>1 ~ <aes c'> <a ees'>1 ~ <a ees'>1( <bes ees'>4) r4 r2 R1
 R1 R1 R1 R1 R1 R1 R1 R1
 << { ees8 ees ees ees ees2:8 ees8 ees ees ees ees ees ees ees
 ees4 g'4 e'\rest ees' d'\rest f' d'\rest bes g'1 f' ees' d' } \\
 { ees8\f ees ees ees ees2:8 ees8 ees ees ees ees ees ees ees
 ees4 c4\rest c2\rest R1 e2\rest ees'2 ~ ees' d' ~ d' c' ~ c' bes } >> <c' ees'>2 <cis' e'> <d d'> <ees! ees'!>
 <d d'>4\staccato << { d'4\rest d'2\rest s1 s1 s1 } \\
 { d4\sf( e fis) g\staccato g\sf( a bes) a\staccato a\sf( d' c') c'( bes\sf a g) } >>
 << { fis4\staccato d( e fis) g\staccato g( a bes) a\staccato a( d' c') c'( bes a g)
 d'4 d'2( cis'4) d'4 d\staccato ees!\staccato ees\staccato
 d\staccato cis'( d') ees\staccato d\staccato cis'( d') ees\staccato d } \\
 { fis4 d2.\sf ~ d4 d2.\sf ~ d4 d2.\sf ~ d4 d\sf d d d d'2\sf cis'4 d' d ees ees d cis'\sf d' ees d cis'\sf d' ees d } >>
 r4 r2 << { d4 } \\ { d4 } >> r4 r2 << { d4 } \\ { d4 } >> r4 r2 R1 R1
 << { ees'4\staccato\p d'8\rest c'\staccato ees'4\staccato d'8\rest c'\staccato } \\ { R1 } >>
 << { <c' ees'>1 ~ <c' d'>1 ~ <bes d'>4 } \\ { s4\< s4 s4 s8 s8\! s8\> s8 s4 s4 s4\! s4 } >> r4 r2 R1 R1
 R1 R1 R1 R1 R1 R1 R1
 << { g2\p( bes) des'4. c'8\staccato bes4\staccato aes\staccato g4 g'( e'! des' c' bes aes g)
 f4 r r2 f4\p r8 c8 f4 r8 c8 g4 r r2 g4 r8 c g4 r8 c aes4 r r2 a4 r8 f a4 r8 f bes4 bes r bes r c' r c
 f2\p( aes c' f') ges'4 c'4\rest a2\rest c'4\rest ees'2 ees'4 des' c'4\rest a2\rest c'4\rest des'2 des'4
 ees'4 c'4\rest a2\rest c'4\rest ees'2 ees'4 c'4\rest des'2 des'4 c'4\rest d'!2 d'4 c'4\rest c'2 c'4
 c'4\rest f'4 c'4\rest fis'4 g'4 b( c' d') } \\
 { R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 c4\rest g4\p( a b) } >>
 <c' e'>2_\markup { \italic "cresc." }( <c' ees'>2) <b d'>4 <g b>\p( <a c'> <b d'>)
 <c' e'>2_\markup { \italic "cresc." }( <c' ees'>2) <b d'>4 r r2 R1
 << { b2\rest f'2\<( e'\!\> f'4\!) c'4\rest b2\rest f'2\<( e'\!\> f'4\!) c'4\rest b2\rest f'2\<( e'\!\> f'4\!) c'4\rest} \\
 { R1 R1 R1 R1 R1 R1 } >>
 << { b2\rest f'2( e' f') ~ f'2 ees'! ~ ees' d' ~ d' c' ~ c' b } \\ { R1 R1 R1_\markup { \italic "decresc." } R1 R1 R1 } >>
 <c c'>2\ff <ees ees'> <g g'>4.\sf <f f'>8\staccato <ees ees'>4\staccato <d d'>\staccato
 <c c'>4\staccato r8 <g, g>\staccato <c c'>4\staccato r8 <g, g>\staccato <c c'>4\staccato r r2
 <g b>2\ff <g d'> <g f'>4.\sf <g ees'>8\staccato <g d'>4\staccato <g c'>\staccato
 <g b>4\staccato r8 <fis c'>\p\staccato <g b>4\staccato r8 <fis c'>\staccato <g b>4\staccato r r2 R1 R1
 << { f'4\p\staccato e'8\rest ges'\staccato f'4\staccato e'8\rest ges'\staccato f'4\staccato e'4\rest c'2\rest } \\
 { R1 R1 } >> R1 R1 R1 R1 R1
 R1 R1 R1 R1 r4 <g b>\p( <a c'> <b d'>) <c' ees'>\staccato <c' ees'>( <d' f'> <ees' g'>)
 <f' aes'>4\staccato <f' aes'>( <ees' g'> <d' f'>) <ees' g'>\staccato <ees' g'>( <d' f'> <c' ees'>)
 <b d'>4 r8 <b d'>8\pp <c' ees'>4 r8 <c' ees'> <b d'>4 r8 <b d'> <c' ees'>4 r8 <c' ees'> <b d'>4 r r2
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <c' e'>2\p <b f'> <c' e'>2. <g c'>4 <b d'>\staccato( <b d'>\staccato <b d'>\staccato <b dis'>\staccato)
 <b dis'>2( <c' e'>4) << { f'8\rest c'8 } \\ { bes4 } >>
 <a f'>2\sf( <g e'>4) r8 c'8 <f c'>2\sf( <e c'>4) r8 <d' f'>8
 <c' e'>4\f\staccato <c' e'>\staccato <c' e'>8( <b d'> <a c'> <b d'>) << { d'4.( dis'8 e'4) } \\ { b2( c'4) } >> r4
 R1 R1 R1 R1 R1 R1 r4 <e' g'>\p\staccato( <e' g'>\staccato <e' g'>\staccato)
 <e' g'>2\< <d' g'>4.\!\>( <c' g'>8\!) <f f'>4\p r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 << { d'4\rest d'\pp\staccato( d'\staccato d'\staccato)
 e'1 ~ e'4 e'4\staccato( e'\staccato e'\staccato) f'1 ~ f'4 f'4\staccato( f'\staccato f'\staccato)
 fis'1 ~ fis'4 fis'4\staccato( fis'\staccato fis'\staccato) g'4 c'4\rest c'2\rest } \\ { R1 R1 R1 R1 R1 R1 R1 R1 } >>
 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <c c'>2\fp <e e'> <g g'>4. <f f'>8\staccato <e e'>4\staccato <d d'>\staccato
 <c c'>4\staccato <bes, bes>\staccato <aes, aes>\staccato <g, g>\staccato <f, f>4 r4 r2 R1 R1
 <g b>2\f <b d'> <d' f'>4.\sf <c' ees'>8\staccato <b d'>4\staccato <aes! c'>\staccato
 <g b>4\staccato <f aes>\staccato <ees g>\staccato <d f>\staccato
 <c ees>4\ff <c' ees'>2 <c' ees'>4 ~ <c' ees'> <c' ees'>2 <c' ees'>4 ~ <c' ees'>
 <c' ees'>2 <c' ees'>4 ~ <c' ees'> <c' ees'>2 <c' ees'>4 ~ <c' ees'>2\sf^\fermata r2^\fermata
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <c c'>2\ff <aes, aes> <f, f> <g, g> << { c4 } \\ { c4 } >> r4 <c c'>\staccato r
 r2 <c' ees'>4\staccato r r2 <c c'>4 r <g g'> r <ees ees'> r
 <c c'>4 r r r8 r16 <c, c>16\ff <c, c>4 r r r8 r16 <c, c> <c, c>1^\fermata \bar "|."
}


 cornies = {
 \set Staff.midiInstrument = "english horn"
 \clef treble
 \key c \major
 \time 4/4
 R1 R1 R1 R1 <e' e''>2\p <e' e''>
 <e' e''>4.\sf <e' e''>8\staccato <e' e''>4\staccato <e' e''>\staccato
 <e' e''>4\staccato r <e' e''>\staccato r <e' e''>\staccato r4 r2 R1 R1 R1
 r4 << { d''2 d''4 e''2 } \\ { d''2\sf d''4 e'2 } >> r2
 r4 <e' e''>2\sf <e' e''>4
 <e' e''>4\staccato <d'' f''>\ff\staccato << { e''4\staccato } \\ { e''4 } >> <e' e''>4\staccato
 <e' e''>4 r r2 R1 R1 <e' e''>4\p r <e' e''> r <e' e''> r r2
 R1 R1 <g' d''>4\p r <g' d''> r
 <c' c''>2\f\staccato <e' e''>\staccato <g' g''>4. <g' f''>8 <g' e''>4 <g' d''>
 <e' c''>1\sf ~ <e' c''>4 r r2 R1 R1 <g' d''>1\sf ~ <g' d''>4 <g' d''> <g' d''> <g' d''>
 <c' c''>1\ff ~ <c' c''>4 <c' c''> <c' c''> <c' c''> <c' c''>1 ~ <c' c''>4 <c' c''> <c' c''> <c' c''>
 <g g'> <g g'>2.\sf ~ <g g'>4 <g g'>2.\sf ~ <g g'>4 <g g'>2.\sf ~ <g g'>4 <g g'>\sf <g g'> <g g'> ~
 <g g'>4 <g g'>2.\sf ~ <g g'>4 <g g'>2.\sf ~ <g g'>4 <g g'>2.\sf ~ <g g'>4 <g g'>\sf <g g'> <g g'>
 <g g'>4 r r2 r4 << { g'4\staccato c''\staccato c''\staccato g'\staccato } \\
 { g'4\f c'\staccato c'\staccato g\staccato } >> r4 r <c' c''>\staccato
 <g g'>4\staccato r r <c' c''>\staccato <g g'>1\fp ~ <g g'>
 <c'' e''>2 <g' d''> <e' c''>2. <e' c''>4 <g' d''> <g g'>\staccato( <g g'>\staccato <g g'>\staccato)
 \tieUp <g g'>2( ~ <c' g'>4) r8 <c' c''>8 <c' c''>2 <c' c''>4 r <c' c''>2 <c' c''>4 r
 r4 <g' d''>( <c'' e''> <d'' f''>) <c'' e''>2( <g' d''>4) r4
 <e' e''>1\pp ~ <e' e''> << { c''4 } \\ { c''4 } >> r4 r2
 <e' e''>1\p <e' e''>1\p ~ <e' e''>1
 <e' e''>4\staccato( <e' e''>\staccato <e' e''>4\staccato <e' e''>4\staccato)
 <e' e''>2 ~ <e' e''>4 r4 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <e' e''>1\f ~ <e' e''> ~ <e' e''>4 <e' e''> <e' e''> <e' e''>
 <c' c''>4\ff << { c''4 } \\ { c''4 } >> r <d'' f''> r4 <e' e''> r <e' e''> <e' e''> r r2 R1 R1
 r2 <e' e''>2\p ~ <e' e''>4 r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 r4 <c' c''>_\markup { \italic "cresc." } <c' c''> <c' c''> <e' e''>2\f <e' e''>
 <e' e''>4\ff r r2 R1 R1 r4 r8 <e' e''>8\staccato <e' e''>4\staccato r8 <e' e''>\staccato
 <e' e''>4\staccato r8 <e' e''>\staccato <e' e''>4\staccato r8 <e' e''>\staccato <e' e''>4\staccato r r2 R1
 r2^\fermata r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <e' e''>1\p ~ <e' e''>4 r4 r2 R1 R1 <g g'>1\p <c' c''>4 r r2 R1 <c' c''>2\ff\staccato <e' e''>2\staccato
 << { g''4.^\sf f''8\staccato e''4\staccato d''\staccato } \\ { g'4 g' g' g' } >> <e' c''>4 r r2 R1
 <c' c''>1\ff ~ <c' c''>4 <c' c''> <c' c''> <c' c''> <c' c''> r r2 R1 R1 R1 R1 R1
 <g g'>1\pp ~ <g g'>1 ~ <g g'>1 ~ <g g'>1 ~ <g g'>4 r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <c'' e''>2\p <g' d''> <e' c''>2. <e' c''>4 <g' d''> <g g'>\staccato( <g g'>\staccato <g g'>\staccato)
 <g g'>2( <c' g'>4) r4 R1 r2 r4 r8 <d'' f''> <c'' e''>4\f\staccato <c'' e''>\staccato <g' d''> <g g'> <g g'>2. r4 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 r2 r4 r8 <g' d''>8\p\staccato <c'' e''>4\staccato r r r8 <g' d''>8\staccato <c'' e''>4\staccato r4 r2 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <e' c''>2\p <c'' e''> <e'' g''>4.\sf <d'' f''>8\staccato <c'' e''>4\staccato <g' d''>\staccato
 <e' c''>4\staccato r8 <g' d''>\staccato <e' c''>4\staccato r8 <g' d''>\staccato <e' c''>4\staccato r r2
 R1 R1 << { <g' d''>1\p ~ <g' d''> } \\ { s4 s4\< s2 s4\!\> s2 s4\! } >>
 <e' c''>4\f r r2 R1 r4 <e' c''> r << { c''4 } \\ { c''4 } >> r4 <c'' d''> r <g' d''>
 <c'' e''>1 ~ <c'' d''>2 <e' e''>2 ~ <e' e''>4 r r2_\markup { \bold "muta in C." } R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 \transposition c
 <g g'>1\p^\markup { "Cor. in C." } ~ <g g'> ~ <g g'> ~ <g g'> ~ <g g'>4 r r2 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <c' c''>2\ff <c' c''> <c' c''>4.\sf <c' c''>8\staccato <c' c''>4\staccato <c' c''>\staccato
 <c' c''>4\staccato r8 <g g'>\staccato <c' c''>4\staccato r8 <g g'>\staccato <c' c''>4\staccato r4 r2
 <g' g''>2\ff <g' g''> <g' g''>4.\sf <g' g''>8\staccato <g' g''>4\staccato <g' g''>\staccato
 <g' g''>4\staccato r <g' g''>\staccato r <g' g''>\staccato r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 <g g'>1^\p ~ <g g'> ~ <g g'> ~ <g g'> ~ <g g'>4 r8 <g' g''>8\pp <g' g''>4 r8 <g' g''>
 <g' g''>4 r8 <g' g''> <g' g''>4 r8 <g' g''> <g' g''>4 r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <c'' e''>2\p <g' d''> <e' c''>2. <e' c''>4 <g' d''>4 <g g'>\staccato( <g g'>\staccato <g g'>\staccato)
 <g g'>2. r8 <c' c''>8 <c' c''>2\sf ~ <c' c''>4 r8 <c' c''>8 <c' c''>2\sf ~ <c' c''>4 r8 <d'' f''>8
 <c'' e''>4\f\staccato <c'' e''> <g' d''> <g' g''> <g' g''>2. r4 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 r2 r4 r8 <g' d''>8\p\staccato
 <c'' e''>4\staccato r r r8 <g' d''>\staccato <c'' e''>4\staccato r r2 R1 R1 R1
 r2 r4 r8 <g' g''>8\p\staccato <g' g''>4\staccato r4 r r8 <g' g''>\staccato <g' g''>4\staccato r r2 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 <e' c''>2\p <c'' e''> <e'' g''>4.\sf <d'' f''>8\staccato <c'' e''>4\staccato <g' d''>\staccato
 <e' c''>4\staccato r8 <g' d''>\staccato <e' c''>4\staccato r8 <g' d''>\staccato <e' c''>4\staccato r r2 R1 R1
 <g' d''>1\p\< ~ <g' d''>1\!\> <c'' e''>4\f\! r4 r2 <c' c''>1\p ~ <c' c''>4 <c' c''> <c' c''> <c' c''> <c' c''> r r2 R1 R1
 <g' g''>1\ff ~ <g' g''>1 ~ <g' g''>4 <g' g''> <g' g''> <g' g''>
 <c' c''>4\ff <c' c''>2  <c' c''>4 ~ <c' c''> <c' c''>2  <c' c''>4 ~ <c' c''>
 <c' c''>2  <c' c''>4 ~ <c' c''> <c' c''>2  <c' c''>4 ~ <c' c''>2\sf^\fermata r2^\fermata
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <c' c''>1\ff <d'' f''>2 <g' d''> <c' c''>4 r <c' c''>4\staccato r r2 <c' c''>4\staccato r r2 <c' c''>4 r
 <c' c''>4 r <c' c''>4 r <c' c''>4 r r r8 r16 <c' c''>16\ff <c' c''>4 r r r8 r16 <c' c''> <c' c''>1^\fermata \bar "|."
}


 trombe = {
 \set Staff.midiInstrument = "english horn"
 \clef treble
 \key c \major
 \time 4/4
 R1 R1 R1 R1 R1 R1 R1 R1 R1 r4 <c' c''>2\sf <c' c''>4 <c' c''>2 r
 r4 << { f''2 f''4 f''2 } \\ { f''2\sf f''4 f''2 } >> r2 r4 <g' d''>2\sf <g' d''>4
 <c' c''>4\staccato <c' c''>\ff\staccato <c' c''>\staccato <g g'>\staccato
 <c' c''>4\staccato r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <e' c''>2\p <g' d''> <e' c''>2. <e' c''>4 <g' d''>4 <g g'> <g g'> <g g'>
 <g g'>2 ~ <g g'>4 r8 <c' c''>8 <c' c''>2\sf ~ <c' c''>4 r8 <c' c''>
 <c' c''>2\sf ~ <c' c''>4 r8 <d'' f''> <c'' e''>4 <g g'> <g g'> <g g'> <g g'>2. r4
 R1 R1 r2 <g' d''>2_\markup { \italic "cresc." }
 <c' c''>4\f\staccato <c' c''>\staccato <c' c''>\staccato <g g'>\staccato
 <c' c''>1\fp ~ <c' c''>1 ~ <c' c''>4 <c' c''> <c' c''> <c' c''> <c' c''>1\fp R1 R1
 <g g'>1\f ~ <g g'> ~ <g g'>4 <g g'> <g g'> <g g'> <c' c''>\ff <c' c''> r <c' c''>
 r4 <c' c''> r <g g'> <c' c''> r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 r4 <c' c''>4_\markup { \italic "cresc." } <c' c''> <c' c''> <c' c''>2\f <g g'>
 <c' c''>4\ff r r2 R1 <c' c''>4 r8 <g g'> <c' c''>4 r8 <g g'>
 <c' c''>4 r r r8 <g g'>\staccato <c' c''>4\staccato r r r8 <g g'>\staccato <c' c''>4\staccato r r2
 <c' c''>4\ff r <c' c''> r
 <c' c''>2^\fermata r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 r4 << { d''2. ~ d''4 d''2. ~ d''4 d''2. ~ d''4 d'' d'' d'' d'' } \\ { d''2.\sf ~ d''4 d''2.\sf ~ d''4 d''2.\sf ~ d''4 d''\sf d'' d'' d'' } >>
 r4 r2 r4 << { d''4 g' g' d'' } \\ { d''4 g' g' d'' } >> r4 r << { g'4 d'' } \\ { g'4 d'' } >> r4 r << { g'4 d'' } \\ { g'4 d'' } >>
 r4 r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <c' c''>2\ff <c' c''> <c' c''>4.\sf <c' c''>8\staccato <c' c''>4\staccato <c' c''>\staccato
 <c' c''>4\staccato r8 <g g'>\staccato <c' c''>4\staccato r8 <g g'>\staccato <c' c''>4\staccato r4 r2 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <g g'>1 ~ <g g'>2. <g g'>4 <g g'>4 <g g'> <g g'> <g g'> <g g'>2. r8 <c' c''>
 <c' c''>2\sf ~ <c' c''>4 r8 <c' c''> <c' c''>2\sf ~ <c' c''>4 r8 <c' c''> <c' c''>4\f <c' c''> <g g'> <g g'> <g g'>2. r4
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1
 <e' c''>2\p <c'' e''> <e'' g''>4.\sf <d'' f''>8\staccato <c'' e''>4\staccato <g' d''>\staccato
 <e' c''>4\staccato r8 <g' d''>\staccato <e' c''>4\staccato r8 <g' d''>\staccato <e' c''>4\staccato r r2 R1 R1 R1 R1
 <c' c''>1\fp ~ <c' c''>1 ~ <c' c''>4 <c' c''> <c' c''> <c' c''> <c' c''> r r2 R1 R1
 <g g'>1\ff ~ <g g'>1 ~ <g g'>4 <g g'> <g g'> <g g'>
 <c' c''>4\ff <c' c''>2  <c' c''>4 ~ <c' c''> <c' c''>2  <c' c''>4 ~ <c' c''>
 <c' c''>2  <c' c''>4 ~ <c' c''> <c' c''>2  <c' c''>4 ~ <c' c''>2\sf^\fermata r2^\fermata
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 <c' c''>1\ff <d'' f''>2 <g' d''> <c' c''>4 r <c' c''>4\staccato r r2 <c' c''>4\staccato r r2 <c' c''>4 r
 <c' c''>4 r <c' c''>4 r <c' c''>4 r r r8 r16 <c' c''>16\ff <c' c''>4 r r r8 r16 <c' c''> <c' c''>1^\fermata \bar "|."
}


 timpani = {
 \set Staff.midiInstrument = "timpani"
 \clef bass
 \key c \major
 \time 4/4
 R1 R1 R1 R1 R1 R1 R1 R1 R1 r4 c8.\sf c16 c4 c c r r2 R1 R1
 r4 g,8.\sf g,16 g,4 g, c4\staccato c\ff\staccato c\staccato g,\staccato c4 r r2
 R1 R1 g,4\p r g, r c r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 r4 g,4\p g, g,
 c4 r g, r c r r c g, g, g, g, c r r r8 c c2:16\sf c4 r8 c c2:16\sf c4 r8 c g,4 g, g, g, c r r2
 R1 R1 r2 g,8_\markup { \italic "cresc." } g, g, g,
 c4\f\staccato c\staccato c\staccato g,\staccato c\staccato r r2 R1
 r4 c\p c c c\f r r2 R1 R1 g,4\f r r2 R1 r4 g, g, g, c\ff c r c r c r g, c r r2 R1 R1
  R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 r4
 c4_\markup { \italic "cresc." } c c g,2:16\f g,2:16
 c4\ff r r2 R1 c4 r8 g, c4 r8 g, c4 r r r8 g, c4 r r r8 g, c4 r r2 c4\ff r c r
 c2^\fermata r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 c4\pp r8 g, c4 r8 c g,4 r r2 c4\pp r8 g, c4 r8 c g,4 r r2 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 c4\ff r c r c2^\trill c4\staccato c\staccato
 c4\staccato r8 g,\staccato c4\staccato r8 g,\staccato c4\staccato r r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 c4\p r g, r c r r2 r4 g, g, g, c c c c c2:16\sf c4 r8 c c2:16\sf c4 r8 c g,4\f g, g, g, c g, c r
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 r2 r4 r8 g,8\p\staccato c4\staccato r4 r r8 g,\staccato c4\staccato r4 r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 c4\f r r2 R1 r4 c4\p c c c r r2 R1 R1
 g,4\f r r2 R1 r4 g, g, g, c4\ff r r r8. c16 c4.. c16 c4.. c16 c4.. c16 c4.. c16 c2:16 c2:16 g,2\sf^\fermata r2^\fermata
 c4\pp r8 g, c4 r8 g, c4 r r2 c4 r8 g, c4 r8 g, c4 r r2 c4 r8 g, c4 r8 g, c4 r r2 c4 r8 g, c4 r8 g, c4 r r2
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 c16\ff c c c c4:16 c2:16 c2:16 g,2:16 c4 r c\staccato r r2 c4\staccato r r2 c4 r c4 r c r
 c4 r r r8 r16 c16\ff c4 r r r8 r16 c c1^\fermata \bar "|."
}


 pianoone = {
 \set Staff.midiInstrument = "acoustic grand"
 \clef treble
 \key c \minor
 \time 4/4
 R1^\markup { \bold "Allegro con brio" }
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 r2^\fermata s2 c'4\sf\staccato r4 r16 c'( d' ees' f' g' a' b')
 c''4\sf\staccato r4 r16 c''( d'' ees'' f'' g'' a'' b'') <c'' c'''>2\f <ees'' ees'''>
 <g'' g'''>4.\sf <f'' f'''>8\staccato <ees'' ees'''>4\staccato <d'' d'''>\staccato
 <c'' c'''>4\staccato r8 <g' g''>8\staccato <c'' c'''>4\staccato r8 <g' g''>8\staccato
 <c'' c'''>4 r4 r2
 << { <b' d''>2 <d'' f''> } \\ { g'2\p g' } >>
 <g' f'' aes''>2 ~ <g' f'' aes''>8( <ees'' g''>) <d'' f''>\staccato <c'' ees''>\staccato
 << { d''4^\trill f''8 ees'' d''4^\trill f''8 ees''
 ~ ees''( d'' cis'' d'' ees'' e'' f'' fis'') } \\ { b'4( c'' b' c'') b' s4 s2 } >>
 g''2 ~ g''8 fis''16( g'' aes'' g'' f''! ees''!) d''8( c'') c''4\staccato( c''\staccato c''\staccato)
 \acciaccatura c''8 c'''2 ~ c'''8 b''16( c''' des''' c''' bes'' aes'')
 g''8( f'') f''4\staccato( f''\staccato f''\staccato)
 \acciaccatura f''8 f'''2 ~ f'''8 e'''16( f''' g''' f''' ees'''! d''')
 \tupletSpan 4
 \tuplet 3/2 { c'''8([ b'' ais''!]) b''\staccato[ c'''\staccato cis'''\staccato]
 d'''\staccato[ ees'''\staccato e'''\staccato] f'''[ d''' b''] } 
 c'''8( ees'''!) d'''\staccato c'''\staccato bes''!\staccato aes''\staccato g''\staccato f''\staccato
 ees''4^\trill( g''2\sf b'4 c''4) r4 r2 R1 R1 r4
 \tupletSpan 4
 \tuplet 3/2 { g8[ b d'] g'[ b' d''] g''[ fis'' f''] } d''2( ees''4) r R1 R1 r4
 \tuplet 3/2 { bes8[ d' f'] bes'[ d'' f''] bes''[ a'' aes''] } g''4 r r2 R1
 ees'''16\f ees'''g''' \sustainOn  ees''' bes'' bes'' ees''' bes'' g'' g'' bes'' g'' ees'' ees'' g'' ees''
 bes' bes' ees'' bes' g' g' bes' g' ees' ees' g' ees' bes bes ees' \sustainOff g aes4 r r2 R1
 a16 bes b c' cis' d' ees' e' f' fis' g' aes' a' bes' b' c''
 cis''16( d'' ees'' e'' f'' ges'' f'' ges'' f'' ges'' f'' ges'' aes'' ges'' f'' ees'')
 \new Voice { \stemUp d''4\staccato bes''4. bes''8\staccato bes''\staccato bes''\staccato
 \slurUp bes''4^\trill( \grace { a''16[ bes''] } ces'''8 bes'' aes'' ges'' f'' ees'') }
 ees''8( d'') d''2^\markup { \translate #(cons 10 1) { \musicglyph #"scripts.turn" } }( ees''8 f'') f''( ees'')
 ees''2^\markup { \translate #(cons 10 1) { \musicglyph #"scripts.turn" } }( f''8 ges'')
 f''8\staccato_\markup { \italic cresc. } bes''( a'') bes''( a'') bes''( a'') bes''
 \new Voice { \stemUp a''8 bes'' ces''' bes'' aes'' ges'' f'' ees'' }
 ees''8( d'') d''\staccato d''\staccato d''4^\trill( ees''8 f'')
 f''8( ees'') ees''\staccato ees''\staccato ees''4^\trill( f''8 ges'') f''16 bes'' a'' bes'' a'' bes'' c''' bes''
 << { a''2 g''4 g''\rest g''16\rest ges'' f'' ges'' f'' ges'' aes'' ges'' f'' bes'' a'' bes'' a'' bes'' c''' bes'' } \\
 { a'16\rest ees''( d'' ees'' d'' ees'' f'' ees'') d'' bes' a' bes' a' bes' c'' bes' a'2 bes'4 g'4\rest } >>
 r16 <ees'' aes''> <d'' g''> <ees'' aes''> <d'' g''> <ees'' aes''> <f'' bes''> <ees'' aes''>
 r <d'' g''> <c'' fis''> <d'' g''> <c'' fis''> <d'' g''> <ees'' aes''> <d'' g''>
 r <c'' f''> <b' e''> <c'' f''> <b' e''> <c'' f''> <d'' g''> <c'' f''>
 r <bes' ees''!> <c'' f''> <bes' ees''> r <aes' d''> <bes' ees''> <aes' d''>
 r <g' c''> <aes' d''> <g' c''> r <f' bes'> <g' c''> <f' bes'>
 r <ees' aes'> <f' bes'> <ees' aes'> r <d' g'> <ees' aes'> <d' g'>
 r <c' f'> <d' g'> <c' f'> r <bes ees'> <c' f'> <bes ees'>
 \tupletSpan 4
 \tuplet 3/2 { <aes d'>8[ f' ees'] d'[ ees' e'] f'[ fis' g'] aes'[ a' bes'] b'[ c'' cis''] d''[ ees'' e''] f''[ fis'' g''] }
 aes''16 a'' bes'' b'' d'''8( c''') bes''!\staccato aes''\staccato g''\staccato f''\staccato ees''\staccato d''\staccato
 c''\staccato bes'\staccato a'\staccato bes'\staccato c''\staccato d''\staccato ees''\staccato f''\staccato
 g''2( f''8 g'' aes'' f'') ees''2( bes'4.) ees''8 f''4 <f' f''>\staccato( <f' f''>\staccato <fis' fis''>\staccato)
 <fis' fis''>2^\accent( <g' g''>4) r8 ees'' <aes' ees'' aes''>2\sf( <g' ees'' g''>4) r8 ees''
 <c'' ees'' c'''>2\sf( <bes' ees'' bes''>8) r <e'' bes''>4( <f'' a''> <d'' aes''> <ees''! g''> <c'' c'''>)
 ees''2( bes'8) <aes'' c'''>( <g'' bes''> <f'' aes''>) <ees'' g''>4 r r2 R1 R1 R1 R1 R1 R1
 r2 r4 r8 ees'' <ees'' aes''>2( <ees'' g''> <ees'' c'''> <e'' bes''>)
 a''16 bes'' c''' bes'' a'' bes'' c''' d''' ees''' d''' c''' bes'' a'' g'' f'' ees''
 d''16 ees'' f'' g'' aes''! bes'' c''' bes'' aes'' g'' f'' ees'' d'' c'' bes' aes'
 g'8\prall([ f']) f''\prall([ ees'']) d''\prall([ c'']) bes'\prall([ aes'])
 aes'\prall([ g']) c''\prall([ bes']) bes'\prall([ aes']) g'\prall([ f']) ees'4 r r2 R1
 s2 \tupletSpan 4 \tuplet 3/2 { aes16[ c' f'] } aes'32[ c'' f'' aes'']
 \tuplet 3/2 { c'''8\staccato[ aes''\staccato f''\staccato] }
 f''8^\prall( ees'') ees''\staccato ees''\staccato ees''^\prall( d'') d''\staccato d''\staccato
 ees''4\staccato <ees'' bes''>\staccato( <ees'' bes''>\staccato <ees'' bes''>\staccato)
 <ees'' bes''>2( <d'' aes''>4. <ees'' ges''>8) <ges'' ees'''>2( <g'' des'''>4. <aes'' ces'''>8)
 << { \hideNotes ces'''1 ~ \unHideNotes ces'''1 } \\
 { ces'''1^\markup { }^\markup { }^\markup { }^\markup { \flat } \startTrillSpan s2 s4 s8 s16 \stopTrillSpan s16 } >>
 bes''4^\trill^\markup { \flat }( \grace { a''16[ bes''] } des'''8 bes'') aes''4^\trill( \grace { g''!16[ aes''] } ces'''8 aes'')
 ges''4^\trill( \grace { f''16[ ges''] } bes''8 ges'') f''4^\trill^\markup { \flat }( \grace { e''16[ f''] } bes''8 aes'')
 \tupletSpan 4
 \tuplet 3/2 { ges''8[ f'' ges''] bes''[ aes'' ges''] f''[ e'' f''] aes''[ ges'' f'']
 ees''![ d'' ees''] ges''[ f'' ees''] d''[ ees'' f''] bes'[ c'' d''] }
 ees''16 f'' g''! aes'' bes'' aes'' g'' f'' ees'' d'' c'' bes' a' bes' c'' d''
 ees'' f'' g'' aes''! bes'' aes'' g'' f'' ees'' d'' c'' bes' a' bes' c'' d''
 ees'' d'' ees'' f'' g'' g' a' b' c'' b' c'' d'' ees'' ees' f' g'
 aes'! g' aes' bes'! c'' c' d' e' f' e' f' g' aes' g' aes' g' aes' g' aes' g' aes' g' aes' g' aes' g' f' ees'! d' c' bes aes
 g ees' bes g aes f' c' aes g ees' bes g f d' aes f
 <g ees'>4 r r16 bes' bes'' bes' bes'' bes' bes'' bes' bes''4 r r16 bes' bes'' bes' bes'' bes' bes'' bes'
 bes''16 g'' g''' g'' g''' g'' g''' g'' g''' ees'' ees''' ees'' ees''' ees'' ees''' ees''
 ees''' c'' c''' c'' c''' c'' c''' c'' c''' c'' c''' c'' c''' c'' c''' c''
 \new Voice { c'''8 \change Staff="nine" \stemUp aes16 g aes g aes g f e f g aes bes c' bes
 aes bes g aes f g ees! f d ees c d bes, c aes, bes,
 g,^\staccato^\ff ees bes, g bes,^\staccato g ees bes ees\staccato bes g ees'
 g\staccato \change Staff="eight" ees' \change Staff="nine" bes \change Staff="eight" g'
 bes\staccato g' ees' bes' \stemDown ees'\staccato bes' g' ees''
 g'\staccato ees'' bes' g'' bes'\staccato g'' ees'' bes''
 \change Staff="nine" \stemUp c^\staccato aes ees c' ees^\staccato c' aes ees'
 aes\staccato \change Staff="eight" ees' c' aes' c'\staccato aes' ees' c''
 \stemDown ees'\staccato c'' aes' ees'' aes'\staccato ees'' c'' aes''
 c''\staccato aes'' ees'' c''' ees''\staccato c''' aes'' ees'''
 \change Staff="nine" e16\rest \stemUp a,( c ees ges4) \change Staff="eight" r16 \slurUp a( c' ees' ges' a c' ees'
 \stemDown ges' a' c'' ees'' ges'' a' c'' ees'' ges'' a'' c''' ees''' ges''' ees''' c''' a'' bes'') d'''( ees''' d''') }
 ees'''4 r16 d'''( ees''' d''') ees'''4 r16 d'''( ees''' d''') ees'''4 r16 d'''( ees''' d''' ees''' d''' ees''' d''' )
 ees'''1 \startTrillSpan ~ ees'''1 ~ ees'''1 ~ ees'''2 e''' \stopTrillSpan
 << { \hideNotes f'''1 ~ \unHideNotes f'''1 } \\ { f'''1 \startTrillSpan s2 s4 s8 s16 s32 \stopTrillSpan s32 } >>
 bes'''2^\trill ~ bes'''16 aes''' g''' f''' ees''' d''' c''' bes''
 aes''16 g'' f'' ees'' d'' c'' bes' aes' g'32[ f' ees' d' c' bes aes g] s4
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 r2 r16 \new Voice { \change Staff="nine" \stemUp \slurUp d^\f( e fis g a b cis') }
 d'4\sf\staccato r4 r16 d'( e' fis' g' a' b' cis'') d''4\staccato r4 r16 d''( e'' fis'' g'' a'' b'' cis''')
 d'''4\ff\staccato r8 a''\staccato d'''4\staccato r8 a''\staccato d'''4\staccato r r2 R1 R1 R1
 <g' g''>2\p <bes' bes''> <d'' d'''>4. <c'' c'''>8\staccato <bes' bes''>4\staccato <a' a''>\staccato
 <g' g''>4\staccato r r2
 r8 d'''8( cis''' d''' c''' bes'' a'' g'') \grace { fis''32[ g'' a''] } g''2( fis''4) r4
 r8 ees'''8( d''' c''' bes'' a'' g'' fis'') a''2( g''4) r4 r8 fis'''( g''' fis''' g''' f''' ees''' d''')
 f'''8( ees''' d''' c''' bes'' a'' c''' ees''') ees'''( g'') g''\staccato g''\staccato g''( fis'') fis''\staccato fis''\staccato
 g''4 r r2 R1 e'16 e'' dis'' e'' f' f'' e'' f'' g' g'' fis'' g'' aes'! aes''! g'' aes''
 bes' bes'' a'' bes'' c'' c''' b'' c''' d''! d''' cis''' d''' e'' e''' dis''' e''' <f'' f'''>4 r r2
 r8 c'''8( b'' c''' bes'' aes'' g'' f'') \grace { e''32[ f'' g''] } f''2( e''4) r
 r8 c'''( des''' c''' des''' bes'' g'' e'') g''2( f''4) r r8 e'''8( f''' e''' f''' ees''' des''' c''')
 ees'''8( des''' c''' bes'' aes'' g'' bes'' des''') des'''( f'') f''\staccato f''\staccato f''( e'') e''\staccato e''\staccato
 f''4 r r2 r4 aes''\p\staccato( aes''\staccato aes''\staccato)
 \tupletSpan 4
 \tuplet 3/2 { ges''8[ aes'' bes''] aes''[ ges'' f''] ees''[ f'' ges''] f''[ ees'' des'']
 c''[ des'' ees''] des''[ c'' bes'] aes'[ bes' aes'] ges'[ aes' ges']
 f'[ des' f'] aes'[ f' aes'] des''[ aes' des''] f''[ des'' f'']
 aes''[ f'' aes''] des'''[ aes'' des'''] f'''[ des''' aes''] des'''[ aes'' f'']
 ges''[ aes'' bes''] aes''[ ges'' f''] ees''[ f'' ges''] f''[ ees'' des'']
 c''[ des'' ees''] des''[ c'' bes'] aes'[ bes' aes'] ges'[ aes' ges']
 f'[ des' f'] aes'[ f' aes'] des''[ aes' des''] f''[ des'' f''] d''![ b' d''] f''[ d'' f''] b''[ f'' b''] d'''[ b'' d''']
 g''[ ees'' g''] c'''[ g'' c'''] ees'''[ c''' ees'''] g'''[ f''' ees''']
 des'''[ c''' des'''] f'''[ ees''' des'''] c'''[ b'' c'''] ees'''[ d''' c'''] } b''4 r r2
 r2 \afterGrace fis'''2\sf { e'''16[ fis'''] } g'''4 r r2 r2 \afterGrace fis'''2\sf { e'''16[ fis'''] }
 g'''4 r8 g''16( g''') r8 d''16( d''') r8 b'16( b'') r8 g'16( g'') r8 d'16( d'') r8 b16( b') r8 g16( g')
 r8 aes16( aes') r8 aes16( aes') r8 c'16( c'') r8 f'16( f'') r8 aes'16( aes'') r8 c''16( c''') r8 f''16( f''') r8 aes'16( aes'')
 r8 a'16( a'') r8 ees''16( ees''') r8 c''16( c''') r8 a'16( a'') r8 f'16( f'') r8 ees'16( ees'') r8 c'16( c'') r8 a16( a')
 r8 bes16( bes') r8 bes16( bes') r8 des'16( des'') r8 f'16( f'')
 r8 bes'16( bes'') r8 des''16( des''') r8 f''16( f''') r8 bes'16( bes'')
 r8 b'16( b'') r8 f''16( f''') r8 d''!16( d'''!) r8 b'16( b'') r8 g'16( g'') r8 f'16( f'') r8 d'16( d'') r8 b16( b')
 r8 c'16( c'') r8 ees'16( ees'') r8 g'16( g'') r8 c''16( c''') r8 f'16( f'') r8 aes'16( aes'') r8 d''16( d''') r8 f''16( f''')
 g'''16( fis''' g''' fis''' g''' fis''' g''' fis''' g''' fis''' g''' fis''' g''' fis''' g''' fis''')
 \new Voice { \tupletSpan 4
 \tuplet 5/4 { g'''16[ f'''! ees''' d''' c'''] } \tuplet 6/4 { b''[ aes'' g'' f'' ees'' d''] c''[ b' aes' g' f' ees'] }
 \stemUp d'32[ c' \change Staff="nine" b aes g f ees d] } s1 R1 R1 R1 R1 R1 R1 R1 R1
 r8 bes''8\staccato bes''\staccato bes''\staccato bes''( g'') e''\staccato bes'\staccato a'4 r4 r2
 r8 ees'''8\staccato ees'''\staccato ees'''\staccato ees'''( c''') a''\staccato ees''\staccato d''4 r4 r2
 r8 aes''!8\staccato aes''\staccato aes''\staccato aes''( f'') d''\staccato aes'\staccato
 g'8\staccato f'''\staccato f'''\staccato f'''\staccato f'''( d''') b''\staccato f''\staccato ees''\staccato
 <ees''' g'''>8\staccato <ees''' g'''>\staccato <ees''' g'''>\staccato
 <ees''' g'''>( <c''' ees'''>) <g'' c'''>\staccato <ees'' g''>\staccato
 <ees'' g''>( <d'' f''>) <d'' f''>\staccato <d'' f''>\staccato <d'' f''>( <c'' ees''>) <c'' ees''>\staccato <c'' ees''>\staccato
 <b' d''>4\staccato g''4.\sf g''8\staccato g''\staccato g''\staccato
 g''4^\trill( \grace { fis''16[ g''] } aes''8 g'' f'' ees'' d'' c'')
 c''8( b') b'2^\markup { \translate #(cons 8 1) { \musicglyph #"scripts.turn" } }( c''8 d'')
 d''8( c'') c''2^\markup { \translate #(cons 8 1) { \musicglyph #"scripts.turn" } }( d''8 ees'')
 d''8\staccato g''16 g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g'''
 g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g'''
 g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g'''
 g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g''' g'' g'''
 << { \hideNotes  g''1 ~ \unHideNotes g''1 } \\
 { g''1^\markup { }^\markup { }^\markup { }^\markup { \natural } \startTrillSpan s2 s4 s8 s16 \stopTrillSpan s16 } >>
 fis''1 \startTrillSpan \afterGrace f''!1 { e''8[ \stopTrillSpan g'' f''] } e''2( d''8 e'' f'' d'') c''2( g'4.) c''8
 d''4 <d' g' d''>\staccato( <d' g' d''>\staccato <dis' g' dis''>\staccato) <dis' g' dis''>2^\accent( <e' g' e''>4) r8 c''8
 <f' c'' f''>2\sf( <e' c'' e''>4) r8 c'' <a' c'' a''>2\sf( <g' c'' g''>8) r8
 <cis'' g''>4( <d'' fis''> <b' f''> <c''! e''> <a' a''>) c''2( b'8) <f'' a''>([ <e'' g''> <d'' f''>]) <c'' e''>4\staccato r r2
 R1 R1 R1 R1 R1 R1 r2 r4 r8 c''8 <c'' f''>2( <c'' e''> <c'' a''> <cis'' g''>)
 <d'' fis''>16 g'' a'' b'' c''' b'' a'' b'' c''' b'' a'' g'' fis'' e'' d'' c''
 b'16 d'' f'' b'' d''' b'' f''' e''' f''' e''' d''' c''' b'' a'' g'' f''
 f''8^\prall([ e'']) d'''^\prall^\markup { }^\markup { \natural }([ c''']) b''^\prall([ a'']) g''^\prall([ f''])
 f''^\prall([ e'']) a''^\prall^\markup { }^\markup { \natural }([ g'']) g''^\prall([ f'']) e''^\prall([ d'']) c''4 r r2 R1
 \new Voice { \change Staff="nine" f4\rest \stemUp
 \tupletSpan 4 \tuplet 3/2 { r8 a,8[ d] f16[ a d'] }
 \change Staff="eight" f'32[ a' d'' f''] \stemDown \tuplet 3/2 { a''8\staccato[ f''\staccato d''\staccato] } }
 d''8^\prall^\markup { }^\markup { \natural }( c'') c''\staccato c''\staccato c''^\prall( b') b'\staccato b'\staccato
 c''4\staccato <c'' g''>\staccato( <c'' g''>\staccato <c'' g''>\staccato)
 <c'' g''>2( <b' f''>4. <c'' ees''!>8) <f'' c'''>2( <e'' bes''!>4. <f'' aes''!>8)
 aes''1 \startTrillSpan ~ aes''2 ~ \tuplet 3/2 { aes''16[ \stopTrillSpan g'' aes''] } bes''32[ c''' d''' ees''']
 \tuplet 6/4 { f'''16( ees''' d''' c''' bes'' aes'') }
 g''4^\trill( \grace { f''16[ g''] } bes''8[ g'']) f''4^\trill( \grace { e''16[ f''] } aes''8[ f''])
 ees''4^\trill( \grace { d''16[ ees''] } g''8[ ees'']) d''4^\trill( \grace { cis''16[ d''] } g''8[ f''])
 \tupletSpan 4 \tuplet 3/2 { ees''8[ d''' ees'''] g'''[ f''' ees''']
 d'''[ cis''' d'''] f'''[ ees''' d'''] c'''![ b'' c'''] ees'''[ d''' c'''] b''[ c''' d'''] g''[ a'' b''] }
 c'''16 d''' e''' f''' g''' f''' e''' d''' c''' b'' a'' g'' fis'' g'' a'' b'' c''' d''' e''' f''' g''' f''' e''' d''' c''' b'' a'' g'' fis'' g'' a'' b''
 c'''16 b'' c''' d''' e''' e'' fis'' gis'' a'' gis'' a'' b'' c''' c'' d'' e'' f''! e'' f'' g''! a'' a' b' cis'' d'' cis'' d'' e'' f'' e'' f'' e''
 f''16 e'' f'' e'' f'' e'' f'' e'' f'' e'' d'' c'' b' a' g' f' e' c'' g' e' f' d'' a' f' e' c'' g' e' d' b' f' d'
 <e' g' c''>4 r4 r16 g'' g''' g'' g''' g'' g''' g'' g'''4 r r16 g'' g''' g'' g''' g'' g''' g''
 g'''16 e'' e''' e'' e''' e'' e''' e'' e''' c'' c''' c'' c''' c'' c''' c'' c''' a' a'' a' a'' a' a'' a' a'' a' a'' a' a'' a' a'' a'
 \new Voice { \stemDown a''16 \change Staff="nine" \stemUp a,[ b, cis] d cis d e f cis' d' e'
 \change Staff="eight" f' g' a' g' f' g' e' f' d' e' c' d' \change Staff="nine" b c' a b g a f g
 e\staccato^\ff c' g e' g\staccato e' c' g' c'\staccato \change Staff="eight" g' e' c'' e'\staccato c'' g' e''
 \stemDown g'\staccato e'' c'' g'' c''\staccato g'' e'' c''' e''\staccato c''' g'' e''' g''\staccato e''' c''' g'''
 \change Staff="nine" \stemUp a,\staccato f c a c\staccato a f c'
 f\staccato c' a \change Staff="eight" f' \change Staff="nine" a\staccato \change Staff="eight" f' c' a'
 c' a' f' c'' \stemDown f'\staccato c'' a' f'' a'\staccato f'' c'' a'' c''\staccato a'' f'' c'''
 \change Staff="nine" \stemUp r16 \slurUp fis,( a, c ees!4)
 a16\rest fis( a c' ees'! fis a c' \change Staff="eight" ees'! fis' a' c'' ees''! fis' a' c''
 \stemDown ees'' fis'' a'' c''' ees'''! c''' a'' fis'' g'') b''( c''' b'') } c'''4 r16 b''( c''' b'') c'''4
 r16 b''( c''' b'') c'''4 r16 b''( c''' b'' c''' b'' c''' b'')
 c'''1\p ~ \startTrillSpan c'''1 ~ c'''1 ~ c'''2 cis'''2 \stopTrillSpan
 << { \hideNotes  d'''1 ~ \unHideNotes d'''1 } \\
 { d'''1^\markup { }^\markup { }^\markup { }^\markup { \natural } \startTrillSpan s2 s4 s8 s16 \stopTrillSpan s16 } >>
 g'''16\ff( fis''' g''' fis''') \tuplet 5/4 { g'''16([ f''' e''' d''' c''']) } \tuplet 5/4 { b''16([ a'' g'' f'' e'']) } d''16( c'' b' a')
 \new Voice { \stemUp g'16 f' e' d' c' \change Staff="nine" b a g f e d c
 \tupletSpan 4 \tuplet 3/2 { b,16[ a, g,] } b8\rest } R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 r2^\fermata\fermata_\markup { "Cadenza" } \afterGrace d''^\trill^\fermata { c''16[ d''] }
 <g' bes' c'' e''>4\p^\markup { \bold "SOLO." } r4 r2 bes''16\sustainOn des''' bes''_\markup { \italic "pianissimo" } g''
 e'' bes'' g'' e'' des'' g'' e'' des'' bes' e'' des'' bes'\sustainOff <a' c'' f''>4 r r2
 b''16\sustainOn d'''! b'' aes''! f'' b'' aes'' f'' d'' aes'' f'' d'' aes'' f'' d'' b'\sustainOff c''4 r <g' bes' c'' e''> r
 bes''16\sustainOn des''' bes'' g'' e'' bes'' g'' e'' des'' g'' e'' des'' bes' e'' des'' bes'\sustainOff a'4 r <a' c'' f''>4 r
 b''16\sustainOn d'''! b'' aes''! f'' b'' aes'' f'' d'' aes'' f'' d'' aes'' f'' d'' b'\sustainOff
 c''4 r8 <c'' c'''>\staccato <ees'' ees'''>4\staccato r r4 r8 <c'' c'''>\staccato <ees'' ees'''>4\staccato r
 r4 r8 <d'' d'''>\staccato <f'' f'''>4\staccato r r4 r8 <b' b''>\staccato <d'' d'''>4\staccato r
 r8 <c'' c'''> <c'' c'''> <c'' c'''> <ees'' ees'''>4\sf( <c'' c'''>8_\markup { \italic "cresc." }) r8
 r8 <c'' c'''> <c'' c'''> <c'' c'''> <ees'' ees'''>4\sf( <c'' c'''>8) r8
 r8 <d'' d'''> <d'' d'''> <d'' d'''> <f'' f'''>4\sf( <d'' d'''>8) r8 r8 <b' b''> <b' b''> <b' b''> <d'' d'''>4\sf( <b' b''>8) r8
 r8 <c'' c'''>\sf( <ees'' ees'''> <c'' c'''>) r <c'' c'''>\sf( <ees'' ees'''> <c'' c'''>)
 r8 <d'' d'''>\sf( <f'' f'''> <d'' d'''>) r <b' b''>\sf( <d'' d'''> <b' b''>) R1 R1
 c'''16\ff ees''' c''' g'' ees'' c''' g'' ees'' c'' g'' ees'' c'' g' ees'' c'' g'
 \new Voice { \stemUp ees' c'' g' ees' c' g' ees' c' g ees' c' g \change Staff="nine" ees c' g ees
 c16\staccato^\sf \slurUp c( d ees f g a b) c'\staccato^\sf c'( \change Staff="eight" d' ees' f' g' a' b') }
 c''16\staccato\sf c''( d'' ees'' f'' g'' a'' b'') c'''\staccato\sf \ottava #1 c'''( d''' ees''' f''' g''' a''' b''') c''''4\sf
 \ottava #0 r4 r4 r8 r16 c'16\ff c'4 r r r8 r16 c'16 c'1^\fermata \bar "|."
}


 pianotwo = {
 \set Staff.midiInstrument = "acoustic grand"
 \clef bass
 \key c \minor
 \time 4/4
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1R1 R1 R1 R1 R1 R1 R1
 r2^\fermata << { c16\rest^\f c( d ees f g a b) } \\ { c,16\rest c,( d, ees, f, g, a, b,) } >>
 c4\sf\staccato r4 r16 c( d ees f g a b)
 c'4\sf\staccato r4 r16 c( d ees f g a b) <c c'>2\f <ees ees'>
 <g g'>4.\sf <f f'>8\staccato <ees ees'>4\staccato <d d'>\staccato
 <c c'>4\staccato r8 <g, g>8\staccato <c c'>4\staccato r8 <g, g>8\staccato <c c'>4 r4 r2
 <g b d'>2\p <g d' f'> \clef treble << { <f' aes'>2 ~ <f' aes'>8( <ees' g'>)
 <d' f'>\staccato <c' ees'>\staccato } \\ { g2 ~ g4. fis8 } >>
 \clef bass <g b d'>4\staccato r8 <fis c' ees'>\staccato <g b d'>4\staccato r8 <fis c' ees'>\staccato
 <g b d'>4\staccato r r2
 \tupletSpan 4
 \tuplet 3/2 { c8[ ees g] c'[ c c'] ees[ g c'] ees'[ ees ees'] } \clef treble
 \tuplet 3/2 { aes[ c' ees'] aes'[ ees' c'] aes[ c' ees'] aes'[ aes aes'] } \clef bass
 \tuplet 3/2 { f[ aes c'] f'[ f f'] aes[ c' f'] aes'[ aes aes'] } \clef treble
 \tuplet 3/2 { des'[ f' aes'] des''[ aes' f'] des'[ f' aes'] des''[ des' des'']
 b[ d'! f'] b'[ b b'] d'[ f' b'] d''![ d' d''] f'([ aes' b'] f'[ aes' b'] ees'[ g' b'] d'[ f' b']) }
 << { <ees' c''>4 } \\ { c'4 } >> r4 \clef bass <f aes d'>4 r <g c' ees'> r <g d' f'> r
 <c ees g c'>4 r r2 R1 r2 r4
 \tupletSpan 4
 \tuplet 3/2 { g,,8[ b,, d,] g,[ b, d] } r4 r2 \clef treble <c' ees' g'>2. r4 R1 r2 r4
 \clef bass \tupletSpan 4
 \tuplet 3/2 { bes,,8[ d, f,] bes,[ d f] } r4 r2 R1 R1 R1 R1 R1 R1 ces4 r r2 R1
 \tupletSpan 4
 \tuplet 3/2 { bes,8[ d' bes] }
 \new Voice {
 \tupletSpan 4 \tuplet 3/2 {
 \change Staff="nine" \stemUp d[ \change Staff="eight" \stemDown f' \change Staff="nine" \stemUp bes]
 \change Staff="nine" \stemUp f[ \change Staff="eight" \stemDown aes' \change Staff="nine" \stemUp bes]
 \change Staff="nine" \stemUp d[ \change Staff="eight" \stemDown f' \change Staff="nine" \stemUp bes]
 \change Staff="nine" \stemUp ees[ \change Staff="eight" \stemDown ges' \change Staff="nine" \stemUp bes]
 \change Staff="nine" \stemUp ges[ \change Staff="eight" \stemDown bes' \change Staff="nine" \stemUp bes]
 \change Staff="nine" \stemUp ees[ \change Staff="eight" \stemDown ges' \change Staff="nine" \stemUp bes]
 \change Staff="nine" \stemUp ges[ \change Staff="eight" \stemDown bes' \change Staff="nine" \stemUp bes] }
 }
 \tuplet 3/2 { f8[ f' bes] aes[ aes' bes] f[ f' bes] aes[ aes' bes]
 ges[ ges' bes] ees[ ees' bes] ges[ ges' bes] ees[ ees' bes] bes,[ d' bes] d[ f' bes] }
 \new Voice {
 \tupletSpan 4 \tuplet 3/2 {
 \change Staff="nine" f[ \stemUp \change Staff="eight" \stemDown aes' \change Staff="nine" \stemUp bes]
 \change Staff="nine" d[ \stemUp \change Staff="eight" \stemDown f' \change Staff="nine" \stemUp bes]
 \change Staff="nine" ees[ \stemUp \change Staff="eight" \stemDown ges' \change Staff="nine" \stemUp bes]
 \change Staff="nine" ges[ \stemUp \change Staff="eight" \stemDown bes' \change Staff="nine" \stemUp bes]
 \change Staff="nine" ees[ \stemUp \change Staff="eight" \stemDown ges' \change Staff="nine" \stemUp bes]
 \change Staff="nine" ees[ \stemUp \change Staff="eight" \stemDown bes' \change Staff="nine" \stemUp bes] }
 }
 \tuplet 3/2 { f8[ f' bes] aes[ aes' bes] f[ f' bes] aes[ aes' bes]
 ges[ ges' bes] ees[ ees' bes] ges[ ges' bes] ees[ ees' bes] } <bes, bes>4 r
 \clef treble
 << { a'16\rest ges'( f' ges' f' ges' aes' ges') } \\ { bes2 } >> <f' bes>4 r
 << { a'16\rest ees'( d' ees' d' ees' f' ees') } \\ { bes2 } >>
 <d' bes>16\staccato d''16( cis'' d'' cis'' d'' ees'' d'') bes\staccato c'' b'( c'' b' c'' d'' c'')
 bes\staccato bes'( a' bes' a' bes' c'' bes') bes\staccato aes'( g' aes' g' aes' bes' aes')
 bes g' aes' g' \clef bass bes, f' g' f' bes ees' f' ees' bes, d' ees' d'
 bes, c' d' c' bes, bes c' bes bes, aes bes aes bes, g aes g <bes, f>4 r r2 R1 R1 R1
 ees8\p( bes ees' bes d' bes aes bes) g( bes fis bes g bes ees bes) d( bes cis bes d bes bes, bes)
 ees8( bes d' bes) ees'\staccato bes\staccato g\staccato ees\staccato
 c8\staccato ees\staccato aes\staccato c'\staccato \clef treble bes\staccato ees'\staccato g'\staccato bes'\staccato
 aes'\staccato ees'\staccato c'\staccato aes\staccato
 \clef bass g\staccato g'\staccato c\sf\staccato c'\staccato
 f,\sf\staccato f\staccato bes,\sf\staccato bes\staccato ees\sf\staccato ees'\staccato aes\sf\staccato aes'\staccato
 \clef treble << { g'8( fis' g' a' bes') } \\ { bes2 ~ bes8 } >> <aes' c''>8( <g' bes'> <f' aes'>) <ees' g'>4 r r2
 R1 R1 R1 R1 R1 R1 R1 c''2( bes' <aes' c''> <ges' bes'>)
 <f' c'' ees''>4 r r2 r8 d'16 ees' f' g' aes' g' \clef bass f' ees' d' c' bes aes g f
 ees4 \clef treble <c' ees'> r <aes c' f'> r <bes ees'> r \clef bass <bes, d aes> <ees g> r r2 R1
 \tupletSpan 4 \tuplet 3/2 { aes,,8[ c, f,] aes,[ c f] } g,4\rest
 \clef treble <aes c' f'> <bes ees' g'> <bes ees' g'> r <bes f' aes'>
 <ees' g'>4\staccato <ges' bes'>\staccato( <ges' bes'>\staccato <ges' bes'>\staccato)
 <ges' bes'>2( <f' bes'>4. <ees' bes'>8) <ces'' ees''>2( <bes' des''>4. <aes' ces''>8)
 <aes' ces''>2( <ges' bes'>4. <f' aes'>8) <f' aes'>2( <ees' ges'>4. <des' f'>8)
 \clef bass
 \tupletSpan 4
 \tuplet 3/2 { ges8[ bes des'] ges'[ des' bes] ces[ ees aes] ces'[ aes ees]
 des[ ges bes] des'[ bes ges] d[ f aes] bes[ aes f] ees[ ges bes] ees'[ bes ges] aes,[ ces f] aes[ f ces]
 bes,[ ees ges] bes[ ges ees] bes,[ f aes] bes,[ f aes] } ees4 r r2 R1
 \clef treble r4 r8 <d' f'>8\staccato <c' ees'>4\staccato r8 \clef bass <bes des'>8\staccato
 <aes c'>4\staccato r8 <g bes> <f aes> <f aes> <ees g> <ees g>
 <d f>8 <d f> <c ees> <c ees> <bes, d> <bes, d> <c ees> <d f> ees[ g,] c[ aes,] bes,[ a,] bes,[ bes,,]
 ees16 f g aes! bes aes g f ees d c bes, a, bes, c d ees f g aes! bes aes g f ees d c bes, a, bes, c d
 ees d ees f g g, a, b, c b, c d ees ees, f, g, aes,! g, aes, bes,! c c, d, e, f, e, f, g, aes, c, d, e,
 \new Voice { \stemDown f, e, f, g, aes, g, aes, g, f, e, f, g, aes, bes, c bes,
 aes, bes, g, aes, f, g, ees,! f, d, ees, c, d, bes,, c, aes,, bes,, g,,4 e,4\rest e,2\rest }
 r2 r4 r8 <g,, g,>8 \new Voice { \stemDown <aes,, aes,>4 f,4\rest g,2\rest } r2 r4 r8 <aes,, aes,>8
 \new Voice { \stemDown a,,4\sustainOn c,,16\rest a,,( c, ees, ges,4) r16 \slurUp a,( c ees
 ges a c' ees' ges' a c' ees' \clef treble ges' a' c'' ees'' ges'' ees'' c'' a'\sustainOff) }
 bes'4 r8 <bes' ees'' g''!>8\staccato <c'' ees'' aes''!>4\staccato r8 <c'' ees'' aes''>8\staccato
 <bes' ees'' g''>4\staccato r8 <bes' ees'' g''>8\staccato <a' ees'' fis''>4\staccato r8 <a' ees'' fis''>8\staccato
 <bes' ees'' g''>4 r r2 R1 R1 R1 \clef bass
 \tupletSpan 4 \tuplet 3/2 { r8 bes,,\staccato[ d,\staccato]
 f,\staccato[ bes,\staccato d\staccato] f\staccato[ bes,\staccato d\staccato] f\staccato[ bes\staccato d'\staccato]
 \clef treble f'\staccato[ bes\staccato d'\staccato] f'\staccato[ bes'\staccato d''\staccato]
 f''\staccato[ d''\staccato bes'\staccato] aes''\staccato[ f''\staccato d''\staccato] }
 <bes' d'' aes''>4\ff r r2 r2 r4 \clef bass f32[ ees d c bes, aes, g, f,] ees,8 r8 r4 r2
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 r2 \new Voice { \slurDown \stemDown d,16\rest d,( e, fis, g, a, b, cis) } d4\staccato r r16 d( e fis g a b cis')
 d'4\staccato r4 \clef treble r16 d'16( e' fis' g' a' b' cis'')
 d''4\staccato r8 a'\staccato d''4\staccato r8 a'\staccato d''4\staccato r r2 R1 R1 R1
 g2 bes d'4. c'8\staccato bes4\staccato a\staccato g\staccato r r2
 \clef treble r8 d''8( cis'' d'' c'' bes' a' g') \grace { fis'32[ g' a'] } g'2( fis'4) r4
 r8 ees''8( d'' c'' bes' a' g' fis') a'2( g'4) r4 r8 fis''( g'' fis'' g'' f'' ees'' d'')
 f''8( ees'' d'' c'' bes' a' c'' ees'') ees''( g') g'\staccato g'\staccato g'( fis') fis'\staccato fis'\staccato
 g'4 r r2 R1 R1 r4 bes16 bes' bes bes' aes! aes'! aes aes' g g' g g' \clef bass <f f'>4 r r2
 \clef treble r8 c''( b' c'' bes' aes' g' f') \grace { e'32[ f' g'] } f'2( e'4) r
 r8 c''( des'' c'' des'' bes' g' e') g'2( f'4) r r8 e''8( f'' e'' f'' ees'' des'' c'')
 ees''8( des'' c'' bes' aes' g' bes' des'') des''( f') f'\staccato f'\staccato f'( e') e'\staccato e'\staccato
 f'4 r r2 r4 aes'\p\staccato( aes'\staccato aes'\staccato)
 \tupletSpan 4
 \tuplet 3/2 { ges'8[ aes' bes'] aes'[ ges' f'] ees'[ f' ges'] f'[ ees' des']
 \clef bass c'[ des' ees'] des'[ c' bes] aes[ bes aes] ges[ aes ges]
 f[ des f] aes[ f aes] \clef treble des'[ aes des'] f'[ des' f'] aes'[ f' aes'] des''[ aes' des''] f''[ des'' aes'] des''[ aes' f']
 ges'[ aes' bes'] aes'[ ges' f'] ees'[ f' ges'] f'[ ees' des']
 \clef bass c'[ des' ees'] des'[ c' bes] aes[ bes aes] ges[ aes ges]
 f[ des f] aes[ f aes] des'[ aes des'] \clef treble f'[ des' f'] d'![ b d'] f'[ d' f'] b'[ f' b'] d''[ b' d'']
 g'[ ees' g'] c''[ g' c''] ees''[ c'' ees''] g''[ f'' ees''] des''[ c'' des''] f''[ ees'' des''] c''[ b' c''] ees''[ d'' c''] } b'4 r r2
 r2 \afterGrace fis''2\sf { e''16[ fis''] } g''4 r r2 r2 \afterGrace fis''2\sf { e''16[ fis''] }
 g''4 \clef bass g16( g') r8 d16( d') r8 b,16( b) r8 g,16( g) r8 d,16( d) r8 b,,16( b,) r8 g,,16( g,) r8
 aes,,16( aes,) r8 aes,,16( aes,) r8 c,16( c) r8 f,16( f) r8 aes,16( aes) r8 c16( c') r8 f16( f') r8 aes,16( aes) r8
 a,16( a) r8 ees16( ees') r8 c16( c') r8 a,16( a) r8 f,16( f) r8 ees,16( ees) r8 c,16( c) r8 a,,16( a,) r8
 bes,,16( bes,) r8 bes,,16( bes,) r8 des,16( des) r8 f,16( f) r8
 bes,16( bes) r8 des16( des') r8 f16( f') r8 bes,16( bes) r8
 b,16( b) r8 f16( f') r8 d!16( d'!) r8 b,16( b) r8 g,16( g) r8 f,16( f) r8 d,16( d) r8 b,,16( b,) r8
 c,16( c) r8 ees,16( ees) r8 g,16( g) r8 c16( c') r8 f,16( f) r8 aes,16( aes) r8 d16( d') r8 f16( f') r8
 g,16( g) r8 c16( c') r8 ees16( ees') r8 g16( g') r8
 <g,, g,>1 << { c4 g4\rest a2\rest } \\ { c,4 g,4\rest g,2\rest } >> R1 R1 R1 R1 R1 R1 R1 R1 \clef treble
 r8 bes'8\staccato bes'\staccato bes'\staccato bes'( g') e'\staccato bes\staccato a4 r4 r2
 r8 ees''8\staccato ees''\staccato ees''\staccato ees''( c'') a'\staccato ees'\staccato d'4 r4 r2
 r8 aes'!8\staccato aes'\staccato aes'\staccato aes'( f') d'\staccato aes\staccato
 g8\staccato f''\staccato f''\staccato f''\staccato f''( d'') b'\staccato f'\staccato
 ees'\staccato <ees'' g''>8\staccato <ees'' g''>\staccato <ees'' g''>\staccato
 <ees'' g''>( <c'' ees''>) <g' c''>\staccato <ees' g'>\staccato
 <ees' g'>( <d' f'>) <d' f'>\staccato <d' f'>\staccato <d' f'>( <c' ees'>) <c' ees'>\staccato <c' ees'>\staccato
 \clef bass
 \tupletSpan 4
 \tuplet 3/2 { g,8\sustainOn[ b g] b,[ d' g] d[ f' g] b,[ d' g\sustainOff] c\sustainOn[ ees' g] ees[ ees' g] c[ ees' g] ees[ ees' g\sustainOff]
 d\sustainOn[ d' g] f[ f' g] d[ d' g] f[ f' g\sustainOff] ees\sustainOn[ ees' g] c[ c' g] ees[ ees' g] c[ c' g\sustainOff] }
 g,4 r r2 <c c'>4 r r2 <g g'>4 r r2 <c c'>4 r <c, c> r
 \tupletSpan 4
 \tuplet 3/2 { g,8\sf\staccato[ g( fis)] g\staccato[ f\staccato d\staccato] c\sf\staccato[ g( fis)] g\staccato[ ees\staccato c\staccato]
 g,8\sf\staccato[ g( fis)] g\staccato[ f\staccato d\staccato] c\sf\staccato[ g( fis)] g\staccato[ ees\staccato c\staccato] }
 g,4 r r2 R1 R1 R1 c8( g c' g b g f g) e( g dis g e g c g) b,( g ais, g b, g g, g)
 c8( g b g c'\staccato) g\staccato e\staccato c\staccato
 a,\staccato c\staccato f\staccato a\staccato g\staccato c'\staccato e'\staccato g'\staccato
 f'8\staccato c'\staccato a\staccato f\staccato e\staccato e'\staccato a,\staccato\sf a\staccato
 d,8\sf\staccato[ d\staccato] g,\sf\staccato[ g\staccato] c\sf\staccato[ c'\staccato] f\sf\staccato[ f'\staccato]
 << { e'8( dis' e' fis' g') } \\ { g2 ~ g8 } >> \clef treble <f' a'>8([ <e' g'> <d' f'>]) <c' e'>4\staccato r r2 R1 R1 R1 R1 R1 R1 R1
 a'2( g' <f' a'> <ees'! g'>) <d' a' c''>4 r r2 r8 d'16 f' b' f' d'' cis'' d'' c'' b' a' g' f' e' d'
 c'4 \clef bass <a c' f'> r <f a d'> r <g c' e'> r <g, b, d g> <c e g c'>4 r r2 R1
 \new Voice { \stemDown \tupletSpan 4 \tuplet 3/2 { f,,8[ a,, d,] f,8 c,8\rest c,8\rest } c,4\rest }
 <f a d'>4 <g c' e'>4 <g c' e'> r <g d' f'> <c c'>4\staccato \clef treble <ees'! g'>\staccato( <ees' g'>\staccato <ees' g'>\staccato)
 <ees' g'>2( <d' g'>4. <c' g'>8) <aes'! c''>2( <g' bes'!>4. <f' aes'>8) <f' aes'>2( <ees' g'>4. <d' f'>8) <d' f'>2( <c' ees'>4. <bes d'>8)
 \clef bass \tupletSpan 4
 \tuplet 3/2 { ees8[ g bes] ees'[ bes g] aes,[ c f] aes[ f c] bes,[ ees g] bes[ g ees] b,[ d f] b,[ d g]
 c[ ees g] c'[ g ees] f,[ aes, d] f[ d aes,] g,[ c ees] g[ ees c] g,[ d f] g,[ d f] } c4 r r2 R1
 r4 r8 \clef treble <b' d''>8\staccato <a' c''>4\staccato r8 <g' bes'>8\staccato
 <f' a'>4\staccato r8 <e' g'> <d' f'> <d' f'> <c'! e'> <c' e'> \clef bass <b d'> <b d'> <a c'> <a c'> <g b> <g b> <a c'> <b d'>
 c'8[ e] a[ f] g[ fis] g[ g,] c16 d e f! g f e d c b, a, g, fis, g, a, b, c d e f! g f e d c b, a, g, fis, g, a, b,
 c16 b, c d e e, fis, gis, a, gis, a, b, c c, d, e, f,! e, f, g, a, a,, b,, cis, d, cis, d, e, f, a,, b,, cis,
 \new Voice { \stemDown d,16 a,, b,, cis, d, cis, d, e, f, a, b, cis d e f e f g e f d e c d b, c a, b, g, a, f, g,
 e,4 f,4\rest g,2\rest r2 r4 r8 \stemUp <e,, e,>8 \stemDown <f,, f,>4 c,4\rest c,2\rest r2 r4 r8 \stemUp <f,, f,>8
 \stemDown fis,,4 a,,16\rest \slurUp fis,,( a,, c, ees,!4)
 f,16\rest \slurDown fis,( a, c ees! fis a c' ees'! fis a c' \clef treble \stemUp ees'! fis' a' c'' ees''! c'' a' fis') }
 g'4 r8 <g' c'' e''>\staccato <a' c'' f''!>4\staccato r8 <a' c'' f''>8\staccato
 <g' c'' e''>4\staccato r8 <g' c'' e''>\staccato <fis' c'' ees''!>4\staccato r8 <fis' c'' ees''>\staccato <g' c'' e''>4 r r2 R1 R1 R1
 \clef bass \tupletSpan 4
 \tuplet 3/2 { r8 g,,8\staccato[ b,,]\staccato d,\staccato[ g,\staccato b,\staccato] d\staccato[ g,\staccato b,\staccato]
 d\staccato[ g\staccato b\staccato] d'\staccato[ g\staccato b\staccato] \clef treble d'\staccato[ g'\staccato b'\staccato]
 d''\staccato[ b'\staccato g'\staccato] g''\staccato[ b'\staccato g'\staccato] } <g' b' g''>4\sustainOn r4 r2
 \clef bass r2 e,4\rest c,8\rest \tupletSpan 4 \tuplet 3/2 { \slurDown f,16([ e, d,]) } c,4 r r2
 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 r2^\fermata <g b f'>2^\fermata
 <g bes c' e'>4\p r4 r2 \clef treble bes'16\sustainOn des'' bes' g' e' bes' g' e' des' g' e' des' bes e' des' bes\sustainOff <a c' f'>4 r r2
 b'16\sustainOn d''! b' aes'! f' b' aes' f' d' aes' f' d' aes' f' d' b\sustainOff c'4 r \clef bass <g bes c' e'> r
 \clef treble bes'16\sustainOn des'' bes' g' e' bes' g' e' des' g' e' des' bes e' des' bes\sustainOff a4 r <a c' f'>4 r
 b'16\sustainOn d''! b' aes'! f' b' aes' f' d' aes' f' d' aes' f' d' b\sustainOff
 c'4 r8 c'\staccato ees'4\staccato r r4 r8 c'\staccato ees'4\staccato r r4 r8 d'\staccato f'4\staccato r r4 r8 b\staccato d'4\staccato r
 r8 c' c' c' ees'4\sf( c'8) r8 r8 c' c' c' ees'4\sf( c'8) r8 r8 d' d' d' f'4\sf( d'8) r8 r8 b b b d'4\sf( b8) r8
 \clef bass r8 c'\sf( ees' c') r c'\sf( ees' c') r8 d'\sf( f' d') r b\sf( d' b) R1 R1
 r4\sustainOn \clef treble ees'16 c'' g' ees' c' g' ees' c' \clef bass g ees' c' g
 \new Voice { \stemDown ees c' g ees c g ees c g, ees c g, ees, c g, ees,
 c,\staccato\sf \slurDown c,( d, ees, f, g, a, b,) c\staccato\sf c( d ees f g a b) }
 c'16\staccato\sf \clef treble c'([ d' ees'] f' g' a' b') c''\sf\staccato c''( d'' ees'' f'' g'' a'' b''\sustainOff)
 c'''4\sf r r r8 r16 \clef bass <c, c>16\ff <c, c>4 r r r8 r16 <c, c> <c, c>1^\fermata \bar "|."
}


 violinoone = {
 \set Staff.midiInstrument = "violin"
 \clef treble
 \key c \minor
 \time 4/4
 c'2\p^\markup { \bold "Allegro con brio" } ees'
 g'4. f'8\staccato ees'4\staccato d'\staccato
 c'4\staccato r8 g\staccato c'4\staccato r8 g\staccato c'4 r4 r2
 R1 R1 R1 R1 g''2.\p( f''8 ees'') d''( c'') c''2\sf c''4 c'''2.( bes''8 aes'') g''( f'') f''2\sf f''4
 f''2.( ees''8 d'') c''( b') b''2\sf
 << { \stemDown b''4^\trill } \\ { \stemUp s16 s16 a''16( b'') } >>
 c'''4\staccato f''\ff\staccato ees''\staccato d''\staccato
 c''4 r r2 b'2.\p d''8.( c''16) c''4 r r2 R1 R1
 d''2.\p f''8.( ees''16) ees''4 r r2 R1
 << { ees''2\staccato s2 } \\ { \stemUp <g ees'>4_\f s4 \stemDown g''2^\staccato } >>
 bes''4. aes''8\staccato g''4\staccato f''\staccato
 ees''2\sf( ~ ees''8 d'') d''( c'') c''( bes') bes'( aes') aes'( g') g'( f')
 <aes f'>2\staccato aes''2\staccato c'''4.\sf bes''8\staccato aes''4\staccato g''\staccato
 f''2\sf( ~ f''8 ees'') ees''( d'') d''( c'') c''( bes') bes'( b' c'' aes')
 g'2\ff\staccato bes''2\staccato des'''2. g''4\staccato
 aes''2\staccato c'''\staccato ees'''2. a''4\staccato bes''4\staccato bes''2\sf( aes''!4)
 aes''4\staccato ges''2\sf( f''8 ees'') ees''4\staccato d''2\sf( ees''8 f'')
 f''4\staccato ees''2\sf( f''8 ges'')
 f''8( bes'') bes''\sf\staccato bes''\staccato
 bes''\staccato bes''\staccato bes''\staccato aes''\staccato
 aes''( ges'') ges''\sf\staccato ges''\staccato
 ges''\staccato ges''\staccato f''\staccato ees''\staccato
 ees''( d'') d''\sf\staccato d''\staccato d''\staccato d''\staccato ees''\staccato f''\staccato
 f''( ees'') ees''\sf\staccato ees''\staccato ees''\staccato ees''\staccato f''\staccato ges''\staccato
 f''16 f'' f'' f'' f''4:16 ges''2:16\sf f''2:16 a''2:16
 bes''4:16 ges''4:16\sf f''4:16 a''4:16 bes''4:16 ges''4:16\sf f''4:16 a''4:16 bes''4 r r2 R1
 g'2\p f'8( g' aes' f') ees'2 bes4. ees'8 f'4\staccato( f'4\staccato f'4\staccato fis'4\staccato)
 fis'2( g'4) r8 ees'8 aes'2( g'4) r8 ees'8 c''2( bes'4) bes'( a' aes' g' c'') ees'2( d'4) bes'
 g''2\pp f''8( g'' aes'' f'') ees''2 d''8( ees'' f'' d'')
 c''4\staccato( d''\staccato ees''\staccato fis''\staccato) g''2.\<( f''!4\!)
 e''8\p( c'' g' e'') d''( e'' f'' d'') c''( g' e' g') c'( e' g' c'')
 d''( cis'' d'' cis'') d''4\staccato( dis''\staccato) dis''2( e''4) r8 c''!
 f''2\sf( e''4) r8 c'' a''2\sf( g''4) r8 f'' e''4\staccato e''\staccato e''8( d'' c'' d'')
 d''4.( dis''8 e''4) r8 c''8\p
 f''2:16 ees''!2:16 aes''!2:16 g''2:16_\markup { \italic "cresc." } fis''2:16 f''2:16
 ees''!4:16\f d''4:16 c''4:16 b'4:16 c''4 r r2 R1
 r4 e''\p e'' e'' f''2\fp aes''
 c'''4. bes''8\staccato aes''4\staccato_\markup { \italic "cresc." } g''\staccato
 f''4\staccato ees''\staccato des''\staccato c''\staccato b'\f r r2 R1
 r4 b''4:16 b''2:16 c'''4\ff r <f' c'' aes''> r <ees' c'' g''> r <g d' b'> r <g ees' c''> r r2 R1
 r2 aes''4.\p( f''16 d'') d''8( c'') c''\staccato c''\staccato c''( b') b'\staccato b'\staccato
 c''4 r r2 R1 R1 aes'1\p ~ aes'1 <b aes'>2:16_\markup { \italic "cresc." } <b aes'>2:16
 <bes! aes'>2:16 <bes aes'>2:16 fis'2:16 f'2:16 e'4:16\p ees'4:16 d'4:16 g'4:16
 c'4 r4 r aes''4\sf ~ aes''4. g''8\staccato f''\staccato ees''\staccato d''\staccato g''\staccato
 ees''4 r8 ees''\pp c''4 r8 c'' d''4 r8 d'' g'4 r8 g'
 ees''16 c''' c''' c''' c'''4:16_\markup { \italic "cresc." } c'''2:16 c'''2:16\f b''2:16
 c'''4\ff r r2 c'2\ff ees' g'4.\sf f'8\staccato ees'4\staccato d'\staccato
 c'4 r8 g\staccato c'4\staccato r8 g\staccato c'4\staccato r r r8 <d'' b''>\staccato
 <ees'' c'''>4\staccato r r2 c'4\staccato\ff r c'\staccato r
 c'2^\fermata r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 ees'1\p ~ ees'4 ees'\staccato( ees'\staccato ees'\staccato)
 aes'1 ~ aes'4 aes'\staccato( aes'\staccato aes'\staccato) aes'1 ~ aes'4
 aes'( g' b') c''4 c'' r aes' r g' r g' g' r r2 b'2.\p( d''8. c''16) c''4 r r2 R1 R1 d''2.\p( f''8. ees''16) ees''4 r r2 R1
 << { ees''2\staccato g''\staccato bes''4.\sf aes''8\staccato g''4\staccato f''\staccato } \\
 { \stemUp <g ees'>4\ff s4 s2 } >> ees''4 r r2 R1
 aes''2\ff\staccato c'''\staccato ees'''4.\sf des'''8\staccato c'''4\staccato bes''\staccato a''4 r r2 R1
 r4 bes'\p r bes' r bes' r bes' r bes' r bes' r bes' r bes' r bes' r bes'
 r4 bes' r bes' r bes' r bes' r bes' r bes' bes' r r a'( bes'\staccato) r r a'(
 bes'\staccato) bes'\staccato r aes'!\staccato r g'\staccato r f'\staccato ees'\staccato d'\staccato r2
 R1 R1 R1 R1 R1 g'4\p r f' r ees' r r2 R1 R1 aes'4 r g' r c'' r bes' r R1 r2 r4 bes4\p
 g'2( f'8 g' aes' f') ees'2 bes4. ees'8 f'4\staccato( f'\staccato f'\staccato fis'\staccato)
 fis'2( g'4) r8 ees' aes'2\sf( g'4) r8 ees' c''2\sf( bes'4) r8 aes' g'4\f\staccato g'\staccato g'8( f' ees' f')
 f'4.( fis'8 g'4) r R1 R1
 a'1\pp aes' g'2( f' ees' d') ees'4 r r2 R1 r2 r4 f'4\p r ees' r d' ees' r r2 R1 R1 R1
 f'2\p ges'4.( aes'8) bes'4 bes' r aes' r ges' r f' r ges' r f' r ees' r d'
 ees'4 r8 bes\staccato ees'4\staccato r r r8 bes\staccato ees'4\staccato r R1 R1 R1 R1
 r4 r8 bes'8\p\staccato ees''4\staccato r4 r r8 bes'\staccato ees''4\staccato r R1 R1 R1
 f'1\p g'4 r8 bes''8\staccato ees'''4\staccato r R1 r4 r8 c'''8\staccato ees'''4\staccato r R1
 r4 r8 c'''\staccato ees'''4\staccato r R1 r4 g' r aes' r g' r fis'
 g'4 r r2 R1 R1 R1 aes''4\p r r2 R1 d'4 r r2 R1
 <g ees' ees''>4^\f r r c'''4\sf ~ c'''4. bes''8\staccato aes''\staccato g''\staccato f''\staccato bes''\staccato
 g''4 r8 g'' ees''4 r8 ees'' f''4 r8 f'' bes'4 r8 bes' g''4 r8 ees'''8 ees'''4 r8 ees'''
 ees'''4 r8 ees''' d'''4 r8 d''' d'''4 r8 d''' c'''4 r8 c''' c'''4 r8 c''' bes''4 r8 bes'' a''4 r8 a'' g''4 r8 g''
 fis''4 r8 fis'' g''4 r8 cis'' d''4\staccato d'''2\sf( c'''!4) c'''4\staccato bes''2\sf( a''8 g'')
 g''4\staccato fis''2\sf( g''8 a'') a''4\staccato g''2\sf( a''8 bes'') a''8( d''') d'''\staccato\sf d'''\staccato
 d'''8\staccato d'''\staccato d'''\staccato c'''\staccato c'''( bes'') bes''\sf\staccato bes''\staccato
 bes''8\staccato bes''\staccato a''\staccato g''\staccato g''( fis'') fis''\sf\staccato fis''\staccato
 fis''8\staccato fis''\staccato g''\staccato a''\staccato a''( g'') g''\sf\staccato g''\staccato
 g''8\staccato g''\staccato a''\staccato bes''\staccato
 a''16 a'' a'' a'' a''4:16 bes''2:16\sf a''2:16 cis''':16 d'''4:16 bes'':16\sf a''4:16 cis'''4:16
 d'''4:16 bes'':16\sf a''4:16 cis'''4:16
 d'''4 r r2 << { d'4 } \\ { d'4 } >> r r2 << { d'4 } \\ { d'4 } >> r4 r2 R1 R1 R1
 c'4\p\staccato r8^\< a\staccato c'4\staccato r8 a\staccato^\!
 c'8\staccato^\> a\staccato c'8\staccato a\staccato c'8\staccato a\staccato c'8\staccato a\staccato^\!
 g8\p g' g' g' g'2:8 g'2:8 g'2:8 g'2:8 g'2:8 g'2:8 g'2:8 fis'2:8 fis'2:8 fis'2:8 fis'2:8 g'2:8 g'2:8 g'2:8 g'2:8
 r8 g' g' g' r8 a' a' a' r bes' bes' bes' r fis' fis' fis' g'4 r r2 R1 r2 e'2\p ~ e'1
 f'8 aes' aes' aes' aes'2:8 aes'2:8 aes'2:8
 bes'2:8 bes'2:8 bes'2:8 bes'2:8 c''2:8 c''2:8 c''2:8 c''2:8 r8 des'' des'' des'' r g' g' g' r aes' aes' aes' r e' e' e'
 f'2:8 f'2:8 f'2:8 f'2:8 ges'2:8 ges'2:8 ges'2:8 ges'2:8 f'2:8 f'2:8 f'2:8 f'2:8
 ges'2:8 ges'2:8 ges'2:8 ges'2:8 f'2:8 f'2:8 f'2:8 f'2:8 ees'8 ees'' ees'' ees'' ees''2:8
 r8 des'' des'' des'' r8 c'' c'' c'' b''4 r r2
 r2 fis'4\p r8 fis' g'4 r r2 r2 fis'4\p r8 fis' g'4 r g r r2 r4 r8 g8\staccato aes4\staccato r aes\staccato r
 r2 r4 r8 aes8\staccato a4\staccato r a\staccato r r2 r4 r8 a8\staccato bes4\staccato r bes\staccato r
 r2 r4 r8 bes\staccato b4\staccato r b\staccato r r2 r4 r8 b\staccato
 c'4\staccato r r r8 c'_\markup { \italic "decresc." } f'4 r r r8 f' g'4 r r r8 g' g'4 r r r8 g
 c'2\ff ees' g'4.\sf f'8\staccato ees'4\staccato d'\staccato
 c'4\staccato r8 g\staccato c'4\staccato r8 g\staccato c'4\staccato r r2 R1 R1 R1 R1
 e'4\pp\staccato r8 f'8\staccato e'4\staccato r8 f'8\staccato e'4\staccato r r2 R1 R1
 d'4\pp\staccato r8 ees'8\staccato d'4\staccato r8 ees'8\staccato d'4\staccato r r2 f'4 r r2 ees'4 r r2 r4 d'' r c''
 b'4 r4 r2 R1 R1 R1 r4 b4\p( c' d') ees'\staccato ees'( f' g') aes'\staccato aes'( g' f') g'\staccato g'( f' ees')
 d'4 d''\pp r ees'' r d'' r ees'' d''4 r r2 R1 R1 R1 g'4\p r b' r c''4 r r2 R1 R1 c''4 r c'' r c'' r c'' r R1
 r2 r4 g'4\p e''2( d''8 e'' f'' d'') c''( g' e' g' c' e' g' c'') d''( cis'' d'' cis'') d''4\staccato dis''\staccato
 dis''2( e''4) r8 c''! f''2\sf( e''4) r8 c'' a''2\sf( g''4) r8 f'' e''4\f\staccato e''\staccato e''8( d'' c'' d'') d''4.( dis''8 e''4) r4
 R1 R1 fis''1\pp f''! e''2( d'' c'' b') c''4 r r2 R1
 r2 r4 d''4 r c'' r b' c''4 r r2 R1 R1 R1 d'2\p ees'!4.( f'8) g'4 g' r f' r ees' r g' g' ees'' r d'' r c'' r b'
 c''4 r8 g8\staccato c'4\staccato r r4 r8 g8\staccato c'4\staccato r R1 R1 R1 R1
 r4 r8 g''8\p\staccato c'''4\staccato r4 r4 r8 g''8\staccato c'''4\staccato r4
 r4 r8 d''\staccato c''4\staccato r8 bes'!\staccato a'4\staccato r8 g'\staccato f'4\staccato r8 g'\staccato
 f'4\staccato r4 r2 b'1\p c''4 r8 g''8\staccato c'''4\staccato r R1 r4 r8 a''8\staccato c'''4\staccato r R1
 r4 r8 c'''8\staccato ees'''!4\staccato r R1 r4 e' r f' r e' r dis' e'4 r r2 R1 R1 R1 f''4\p r r2 R1 b4 r r2 R1
 <g e' c''>4^\f r r2 R1 r4 e''4\p e'' e'' f''2\fp aes''! c'''4. bes''8\staccato aes''4\staccato g''\staccato
 f''4\staccato_\markup { \italic "cresc." } ees''!\staccato des''\staccato c''\staccato b'\f r4 r2 R1
 r4 b''16\< b'' b'' b'' b''2:16 c'''16\!\ff c''' c''' c''' c'''4:16 c'''2:16 c'''2:16 c'''2:16
 c'''16 g' g' g' g'4:16 g'2:16 g'2:16 fis'2:16 <g g'>2\sf^\fermata r2^\fermata
 e'1\pp^\markup { "SOLO." } ~ e'1 f'1 <aes! f'>1 e'1 ~ e'1 f'1 <aes! f'>1
 ees'!16 ees' ees' ees' ees'4:16 ees'2:16 ees'2:16 ees'2:16 f'2:16 f'2:16 d'2:16 d'2:16
 ees'16 c'' c'' c'' c''4:16 c''2:16 c''2:16 c''2:16 d''2:16 d''2:16 b'2:16 b'2:16
 c''16_\markup { \italic "poco cresc." } ees'' ees'' ees'' ees''4:16 ees''2:16 f''2:16 d''2:16
 ees''16\ff c''' c''' c''' c'''4:16 c'''2:16 d'''2:16 b''2:16 c'''4 r r2 <g' ees'' c'''>4 r r2
 <g' ees'' c'''>4 r c'' r g' r ees' r c'4 r r r8 r16 c'16\ff r4 r r r8 r16 c' c'1^\fermata \bar "|."
}


 violinotwo = {
 \set Staff.midiInstrument = "violin"
 \clef treble
 \key c \minor
 \time 4/4
 c'2\p ees' g'4. f'8\staccato ees'4\staccato d'\staccato
 c'4\staccato r8 g\staccato c'4\staccato r8 g\staccato c'4 r4 r2
 R1 R1 R1 R1 g'2.\p( f'8 ees') d'( c') c'2\sf c'4 c''2.( bes'8 aes') g'( f') f'2\sf f'4
 f'2.( ees'8 d') c'( b) d''2\sf
 << { \stemDown d''4^\trill } \\ { \stemUp s16 s16 c''16( d'') } >>
 ees''4\staccato d''\ff\staccato c''\staccato b'\staccato
 ees'4 r r2 f'2.\p f'8.( ees'16) ees'4 r r2 R1 R1
 aes'2.\p aes'8.( g'16) g'4 r r2 R1
 <g ees'>8\f <g ees'> <g ees'> <g ees'> <g ees'> <g ees'> <g ees'> <g ees'>
 <g ees'>8 <g ees'> <g ees'> <g ees'> <g ees'> <g ees'> <g ees'> <g ees'>
 <g ees'>16\sf <g ees'> <g ees'> <g ees'> <g ees'>4:16 <g ees'>2:16 <g ees'>2:16 <g ees'>2:16
 f'8 c' c' c' c' <aes f'> <aes f'> <aes f'>
 <aes f'>8 <aes f'> <aes f'> <aes f'> <aes f'> <aes f'> <aes f'> <aes f'>
 <aes f'>2:16\sf <aes f'>2:16 <aes f'>2:16 <aes f'>2:16
 <g ees'>16\ff <bes g'> <bes g'> <bes g'> <bes g'>4:16 <bes g'>2:16 <bes g'>2:16 <bes g'>2:16
 <c' aes'>2:16 <c' aes'>2:16 a'4:16 ges''4:16 f''4:16 ees''4:16
 d''4\staccato bes'2\sf( aes'!4)
 aes'4\staccato ges'2\sf( f'8 ees') ees'4\staccato d'2\sf( ees'8 f') f'4\staccato ees'2\sf( f'8 ges')
 f'8( bes') bes'\sf\staccato bes'\staccato bes'\staccato bes'\staccato bes'\staccato aes'\staccato
 aes'( ges') ges'\sf\staccato ges'\staccato ges'\staccato ges'\staccato f'\staccato ees'\staccato
 ees'( d') d'\sf\staccato d'\staccato d'\staccato d'\staccato ees'\staccato f'\staccato
 f'( ees') ees'\sf\staccato ees'\staccato ees'\staccato ees'\staccato f'\staccato ges'\staccato
 d'16 d'' d'' d'' d''4:16 ees''2:16\sf d''2:16 ees''2:16
 d''4:16 ees''4:16\sf d''4:16 ees''4:16 d''4:16 ees''4:16\sf d''4:16 ees''4:16 d''4 r r2 R1
 bes8\p( ees' bes g aes d' bes aes) g( bes ees' g' bes' g' f' ees')
 d'8( bes aes bes aes bes d' bes) d'( bes aes bes g bes ees' g')
 ees'8\staccato ees'( d' ees') ees'8\staccato ees'( d' ees')
 ees'8\staccato ees'( d' ees') ees'8\staccato ees'( e') e'( f' ees'! d' f') ees'( des' c' f')
 g8( a bes a) bes( c' bes aes)
 g'2\pp f'8( g' aes' f') ees'2 d'8( ees' f' d') c' c'' c'' c'' c'' c'' c'' c'' b'4 b'( c'' d'')
 e''8\p( g' c'' g') b'( g' f' g') e'( g' e' g') e'( g' e' c') d'( g' d' g') f'( g' f' g')
 f'8( g' f' g') e'( g' c'' c'') f'2\sf( e'4) r8 c' a'2\sf( g'4) r8 d''
 c''4\staccato c''\staccato c''8( b' a' b') b'2( c''4) r
 f'2:16\p g'2:16 aes'!2:16 c''2:16_\markup { \italic "cresc." } c''2:16 b'2:16
 c''4:16\f aes'4:16 g'4:16 c'4:16
 c'16\fp <g e'> <g e'> <g e'> <g e'>4:16 <g e'>2:16 <g e'>2:16 <g e'>2:16 <g e'>2:16 <g e'>2:16
 f'16\fp aes! aes aes aes4:16 aes2:16 aes2:16 aes2:16_\markup { \italic "cresc." }
 aes16 aes' aes' aes' bes'4:16 aes'4:16 g'4:16
 f'16\f <d' b'> <d' b'> <d' b'> <d' b'>4:16 <d' b'>2:16 <d' b'>2:16 <d' b'>2:16
 <d' b'>4:16 aes''4:16 g''4:16 f''4:16
 ees''4\ff r <f' c'' aes''> r <ees' c'' g''> r <g d' b'> r <g ees' c''> r r2 R1
 r2 r4 aes'4\p r g' r f' ees' r r2 R1 R1 b2\p c'4.( d'8) d'2 ees'4.( f'8)
 f'2:16_\markup { \italic "cresc." } f'2:16 e'2:16 e'2:16 c'2:16 c'2:16 c'2:16\p c'4:16 b4:16
 c'8 <g ees'!> <g ees'> <g ees'> <g ees'> <g ees'> <g ees'> <g ees'>
 r8 <g f'> <g f'> <g f'> <g f'> <g f'> <g f'> <g f'> r\pp <g ees'> <g ees'> <g ees'> r ees' ees' ees'
 r8 d' d' d' r d' d' d' ees'16 ees'' ees'' ees''
 ees''4:16_\markup { \italic "cresc." } ees''2:16 ees''2:16\f d''2:16
 ees''4\ff r r2 c'2\ff ees' g'4.\sf f'8\staccato ees'4\staccato d'\staccato
 c'4 r8 g\staccato c'4\staccato r8 g\staccato c'4\staccato r r r8 <b' g''>\staccato
 <c'' g''>4\staccato r r2 c'4\staccato\ff r c'\staccato r
 c'2^\fermata r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1 c'1\p ~ c'4 c'4\staccato( c'\staccato c'\staccato)
 c'2 f' ~ f'4 f'\staccato( f'\staccato f'\staccato) f'1 ~ f'4 f'( ees' d')
 ees'4 ees' r d' r ees' r f' ees' r r2 f'2.\p f'8.( ees'16) ees'4 r r2 R1 R1 aes'2.\p aes'8.( g'16) g'4 r r2 R1
 <g ees'>2:8\ff <g ees'>2:8 <g ees'>2:8 <g ees'>2:8 <g ees'>4 r r2 R1
 aes'2\ff\staccato c''2\staccato ees''4.\sf\staccato des''8\staccato c''4\staccato bes'\staccato a' r r2 R1
 r4 d'\p r f' r ges' r ees' r d' r f' r ees' r ges' r d' r f' r ges' r ees' r d' r f' r ees' r ges' d' r r ges'(
 f'4\staccato) r r ges'( f'\staccato) f'\staccato r ees'\staccato
 r4 d'\staccato r c'\staccato bes\staccato aes\staccato r2 R1 R1 R1 R1 R1
 ees'4\p r d' r bes r r2 R1 R1 ees'4 r ees' r ees' r ees' r R1 R1
 bes8\p( ees' bes g aes d' bes aes) g( bes ees' g' bes' g' f' ees') d'( bes aes bes aes bes d' bes)
 d'8( bes aes bes g bes ees' g') ees'2\sf ~ ees'4 r8 g' ees'2\sf ~ ees'4 r8 f'
 ees'4\f\staccato ees'\staccato ees'8( d' c' d') d'2( ees'4) r R1 R1
 ees'1\pp f' ees'2( c' bes aes) g4 r r2 R1 r2 r4 c'4\p r bes r aes g r r2 R1 R1 R1
 des'2\p ees'4.( f'8) ges'4 ges' r ees' r des' r bes r bes r ces' r bes r aes
 ees'4 r8 bes\staccato ees'4\staccato r r r8 bes\staccato ees'4\staccato r R1 R1 R1 R1
 r4 r8 bes8\staccato\p ees'4\staccato r r r8 bes\staccato ees'4\staccato r R1 R1 R1
 d'1\p ees'4 r r r8 bes'\staccato ees''4\staccato r r2 r r4 r8 c''8\staccato ees''4\staccato r r2
 r2 r4 r8 ees''\staccato ges''4\staccato r r2 r4 ees' r ees' r ees' r ees'
 ees'4 r r2 R1 R1 R1 d''4\p r r2 R1 aes4 r r2 R1
 <g ees'>16\f <g ees'> <g ees'> <g ees'> <g ees'>4:16 <g ees'>2:16 <aes d'>2:16 <aes d'>2:16
 <g ees'>16 g' g' g' g'4:16 g'2:16 f'2:16 f'2:16 g'16 ees'' ees'' ees'' ees''4:16 ees''2:16
 ees''2:16 d''2:16 d''2:16 c''2:16 c''16 a'' a'' a'' a''4:16 g''2:16 ees''2:16 e''2:16
 d''2:16 cis''4:16 g'4:16 fis'4\staccato d''2\sf( c''!4) c''4\staccato bes'2\sf( a'8 g')
 g'4\staccato fis'2\sf( g'8 a') a'4\staccato g'2\sf( a'8 bes') a'8( d'') d''\staccato\sf d''\staccato
 d''8\staccato d''\staccato d''\staccato c''\staccato c''( bes') bes'\sf\staccato bes'\staccato
 bes'8\staccato bes'\staccato a'\staccato g'\staccato g'( fis') fis'\sf\staccato fis'\staccato
 fis'8\staccato fis'\staccato g'\staccato a'\staccato a'( g') g'\sf\staccato g'\staccato
 g'8\staccato g'\staccato a'\staccato bes'\staccato fis'16 fis'' fis'' fis'' fis''4:16 g''2:16\sf fis''2:16 g''2:16
 fis''4:16 g'':16\sf fis''4:16 g''4:16 fis''4:16 g'':16\sf fis''4:16 g''4:16
 fis''4 r r2 << { d'4 } \\ { d'4 } >> r r2 << { d'4 } \\ { d'4 } >> r4 r2 R1 R1 R1
 c'4\p\staccato r8^\< a\staccato c'4\staccato r8 a\staccato^\!
 c'8\staccato^\> a\staccato c'8\staccato a\staccato c'8\staccato a\staccato c'8\staccato a\staccato^\!
 g8\p d' d' d' d'2:8 d'2:8 d'2:8 d'2:8 d'2:8 d'2:8 d'2:8 d'2:8 d'2:8 d'2:8 d'2:8 d'2:8 d'2:8 f'2:8 f'2:8
 r8 ees' ees' ees' r ees' ees' ees' r g' g' g' r c' c' c' bes4 r r2 R1 bes1\p ~ bes4 des'( c' bes)
 aes8 f' f' f' f'2:8 f'2:8 f'2:8 e'2:8 e'2:8 e'2:8 e'2:8 f'2:8 f'2:8 f'2:8 f'2:8 r8 f' f' f' r f' f' f' r f' f' f' r bes bes bes
 aes8 c' c' c' c'2:8 c'2:8 c'2:8 ees'2:8 ees'2:8 ees'2:8 ees'2:8 des'2:8 des'2:8 des'2:8 des'2:8
 ees'2:8 ees'2:8 ees'2:8 ees'2:8 des'2:8 des'2:8 d'!2:8 d'2:8 c'8 c'' c'' c'' c''2:8
 r8 aes' aes' aes' r8 a' a' a' b'4 r r2
 r2 ees'4\p r8 ees' d'4 r r2 r2 ees'4\p r8 ees' d'4 r g r r2 r4 r8 g8\staccato aes4\staccato r aes\staccato r
 r2 r4 r8 aes8\staccato a4\staccato r a\staccato r r2 r4 r8 a8\staccato bes4\staccato r bes\staccato r
 r2 r4 r8 bes\staccato b4\staccato r b\staccato r r2 r4 r8 b\staccato
 c'4\staccato r r r8 c'_\markup { \italic "decresc." } f'4 r r r8 f' g'4 r r r8 g' g'4 r r r8 g'
 c'2\ff ees' g'4.\sf f'8\staccato ees'4\staccato d'\staccato
 c'4\staccato r8 g\staccato c'4\staccato r8 g\staccato c'4\staccato r r2 R1 R1 R1 R1
 bes4\pp\staccato r8 bes\staccato bes4\staccato r8 bes\staccato bes4\staccato r r2 R1 R1
 aes4\pp\staccato r8 aes\staccato aes4\staccato r8 aes\staccato aes4\staccato r r2 d'4 r r2 c'4 r r2 r4 aes' r a'
 g'4 r4 r2 R1 R1 R1 r4 g4\p( a b) c'\staccato c'( d' ees') f'\staccato f'( ees' d') ees'\staccato ees'( d' c')
 b4 b'\pp r c'' r b' r c'' b'4 r r2 R1 R1 R1 e'4\p r f' r e' r r2 R1 R1 f'4 r e' r a' r g' r R1 R1
 c''8\p( g' c'' g') b'( g' f' g') e'( g' e' g') e'( g' e' c') d'( g' d' g') f'( g' f' g') f'( g' f' g') e'( g' c'') c''
 f'2\sf( e'4) r8 c' a'2\sf( g'4) r8 d'' c''4\f\staccato c''\staccato c''8( b' a' b') b'2( c''4) r4
 R1 R1 c''1\pp d'' c''2( a' g' f') e'4 r r2 R1
 r2 r4 a'4 r g' r f' e' r r2 R1 R1 R1 bes!2\p c'4.( d'8) ees'4 ees' r c' r bes r d' ees' c'' r aes' r g' r f'
 e'4 r8 g8\staccato c'4\staccato r r4 r8 g\staccato c'4\staccato r R1 R1 R1 R1
 r4 r8 g'8\p\staccato c''4\staccato r4 r4 r8 g'8\staccato c''4\staccato r4
 r4 r8 b'\staccato a'4\staccato r8 g'\staccato f'4\staccato r8 e'\staccato d'4\staccato r8 e'\staccato
 d'4\staccato r4 r2 g'1\p g'4 r r r8 g'\staccato c''4\staccato r r2 r2 r4 r8 a'\staccato c''4\staccato r r2
 r2 r4 r8 c''8\staccato ees''!4\staccato r r2 r4 c' r c' r c' r c' c' r r2 R1 R1 R1 b'4\p r r2 R1 d'4 r r2 R1
 <g e'>16\fp <g e'> <g e'> <g e'> <g e'>4:16 <g e'>2:16 <g e'>2:16 <g e'>2:16 <g e'>2:16 <g e'>2:16
 f'16\fp aes! aes aes aes4:16 aes2:16 aes2:16 aes2:16
 aes16 aes'_\markup { \italic "cresc." } aes' aes' bes'4:16 aes'4:16 g'4:16
 f'16\f <d' b'> <d' b'> <d' b'> <d' b'>4:16 <d' b'>2:16 <d' b'>2:16 <d' b'>2:16
 <d' b'>4:16 aes''4:16 g''4:16 f''4:16 ees''16\ff ees'' ees'' ees'' ees''4:16 ees''2:16 ees''2:16 ees''2:16
 ees''16 g' g' g' g'4:16 aes'2:16 g'2:16 fis'2:16 <g g'>\sf^\fermata r2^\fermata
 c'1\pp des'1 c'1 d'!1 c'1 des'1 c'1 d'!1
 c'16 c' c' c' c'4:16 c'2:16 c'2:16 c'2:16 d'2:16 d'2:16 b2:16 b2:16
 c'16 ees' ees' ees' ees'4:16 ees'2:16 ees'2:16 ees'2:16 f'2:16 f'2:16 d'2:16 d'2:16
 ees'16_\markup { \italic "poco cresc." } c'' c'' c'' c''4:16 c''2:16 d''2:16 b'2:16
 c''16\ff ees'' ees'' ees'' ees''4:16 ees''2:16 f''2:16 d''2:16 c''4 r r2 <ees' c'' g''>4 r r2
 <ees' c'' g''>4 r c'' r g' r ees' r c'4 r r r8 r16 c'16\ff r4 r r r8 r16 c' c'1^\fermata \bar "|."
}


 viola = {
 \set Staff.midiInstrument = "viola"
 \clef alto
 \key c \minor
 \time 4/4
 c2\p ees g4. f8\staccato ees4\staccato d\staccato
 c4\staccato r8 g\staccato c'4\staccato r8 g\staccato c'4 r4 r2
 R1 R1 R1 R1 c2\p( ees) aes1\sf f2( aes) des'1\sf b2( d'!) g'2.\sf f'4\staccato
 ees'4\staccato aes'\staccato\ff g'\staccato f'\staccato ees'4 r r2
 d'2.\p b8.( c'16) c'4 r r2 R1 R1
 f'2.\p d'8.( ees'16) ees'4 r r2 R1 bes8\f bes bes bes bes bes bes bes bes bes bes bes bes bes bes bes
 bes16\sf bes bes bes bes4:16 bes2:16 bes2:16 bes2:16
 aes8 aes aes aes aes c' c' c' c' c' c' c' c' c' c' c' bes2:16\sf bes2:16 bes2:16 bes2:16
 bes16\ff <g ees'> <g ees'> <g ees'> <g ees'>4:16 <g ees'>2:16 <g ees'>2:16 <g ees'>2:16
 <aes ees'>2:16 <aes ees'>2:16 a4:16 ges'4:16 f'4:16 ees'4:16
 d'8 bes bes bes bes bes bes bes bes bes bes bes bes bes bes bes
 bes8 bes bes bes bes bes bes bes bes bes bes bes bes bes bes bes
 bes8 bes d bes ees bes f bes ges bes bes bes bes bes bes bes
 bes8 bes bes bes bes bes bes bes bes bes bes bes bes bes bes bes
 bes4 bes'2\sf( a'4) bes'4 bes\staccato ces'\staccato ces'\staccato
 bes4\staccato a'\sf( bes') ces'\staccato bes\staccato a'\sf( bes') ces'\staccato bes r r2 R1
 ees'4\p r bes r ees r r2 r4 bes bes bes ees'
 ees( ees' des') c'2( bes4) r aes2( g4) c'
 f'4 bes ees' aes g2 f8( aes! g f)
 ees'8\pp( g ees' g) d'( g d' g) c'( g c' g) b( g b f) ees c c' c' c' c' c' c' b4 g'\<( a' b'\!)
 c''8\p( g c' g) b( g f g) e( g e g) e( g e c) b( g b g) b( g b g) b( g b g) c'( g e c)
 c'2\sf ~ c'4 r8 e' c'2\sf ~ c'4 r8 a' g'4 g' f' f' f'2( e'4) r
 c''2:16\p c''2:16 c''2:16 c'2:16_\markup { \italic "cresc." } a'4:16 a4:16 d'2:16
 c'4:16\f f'4:16 ees'!4:16 f'4:16
 c'16\fp <bes c'> <bes c'> <bes c'> <bes c'>4:16 <bes c'>2:16
 <bes c'>2:16 <bes c'>2:16 <bes c'>2:16 <bes c'>2:16
 <aes c'>16\fp f f f f4:16 f2:16 f2:16 f2:16_\markup { \italic "cresc." }
 f16 f' f' f' g'4:16 f'4:16 ees'4:16
 d'16\f f' f' f' f'4:16 f'2:16 f'2:16 f'2:16 f'2:16 ees'4:16 d'4:16
 c'4\ff r f' r g'r g r c' r r2 R1 r2 r4 f'4\p r ees' r d' c' ees'\staccato( ees'\staccato ees'\staccato)
 ees'2 d'4.( c'8) aes'2_\markup { \italic "cresc." } g'4.( f'8) f'2\p ees'4.( d'8)
 b2 c'4.( d'8) d'2:16_\markup { \italic "cresc." } d'2:16 des'2:16 des'2:16 a2:16 aes2:16
 g2:16\p g4:16 f4:16 ees8 c' c' c' c' c' c' c' r8 b b b b b b b
 r8\pp c' c' c' r c' c' c' r c' c' c' r b b b
 c'8 c' c'' c'' aes'_\markup { \italic "cresc." } aes' fis' fis' g'8\f g' g' g' g g g g
 c'4\ff r r2 c2\ff ees g4.\sf f8\staccato ees4\staccato d\staccato
 c4 r8 g\staccato c'4\staccato r8 g\staccato c'4\staccato r r r8 g'\staccato c''4\staccato r r2
 c4\ff\staccato r c\staccato r
 c2^\fermata r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 c2\p( ees) aes1 f2( aes) des'1 b2( d'!) g2. g'4 ~ g' g' r c' r c' r d' c' r r2
 d'2.\p( b8. c'16) c'4 r r2 R1 R1 f'2.\p( d'8. ees'16) ees'4 r r2 R1 bes2:8\ff bes2:8 bes2:8 bes2:8 bes4 r r2 R1
 ees8\ff ees' ees' ees' ees'2:8 ees'2:8 ees'2:8 ees'4 r r2 R1
 r4 bes\p r bes r bes r bes r bes r bes r bes r bes r bes r bes r bes r bes r bes r bes r bes r bes
 bes4 r r c'( d'\staccato) r r c'( d'\staccato) d'\staccato  r c'\staccato r bes\staccato r aes\staccato
 g4\staccato f\staccato r2 R1 R1 R1 R1 R1
 bes4\p r aes r g r r2 R1 R1 c'4 r bes r aes r g r R1 R1
 ees'4\p r bes r ees r r2 r4 bes bes bes ees' ees( ees' des') c'2\sf( bes4) r8 bes aes2\sf( g4) r8 c'
 bes4\f bes bes bes bes2 ~ bes4 r R1 R1
 c'1\pp d' ees'2( aes g f) g4 r r2 R1 r2 r4 aes4\p r g r f g r r2 R1 R1 R1
 des'1\p ~ des'4 des' r ces' r bes r aes r ees' r aes r ges r f
 ees'4 r8 bes\staccato ees'4\staccato r r r8 bes\staccato ees'4\staccato r R1 R1 R1 R1
 ees'4\p r r2 ees'4 r r2 R1 R1 R1 bes1\p bes4 r r2 r4 r8 ees'8\staccato g'4\staccato r8 g8\staccato
 aes4\staccato r4 r2 r4 r8 c'8\staccato ees'4\staccato r8 aes\staccato
 a4\staccato r r2 r4 r8 ees'\staccato ges'4\staccato r8 a\staccato bes4\staccato bes r c' r bes r a
 bes4 r r2 R1 R1 R1 f'4\p r r2 R1 f4 r r2 R1
 bes16\f bes bes bes bes4:16 bes2:16 bes2:16 bes2:16 bes16 ees' ees' ees' ees'4:16 ees'2:16
 ees'2:16 d'2:16 ees'16 g' g' g' g'4:16 g'2:16 f'2:16 f'2:16 ees'2:16 ees'2:16 d'2:16 d'2:16
 c'2:16 bes16 bes' bes' bes' bes'4:16 a'4:16 a4:16 g2:16
 a8 d' fis\sf d' g d' a d' bes( d') d'\sf\staccato d'\staccato d' d' d' d' d' d' d'\sf d' d' d' d' d' d' d' d'\sf d' d' d' d' d'
 d'8 d' fis\sf d' g d' a d' bes16 d' d' d' d'4:16\sf d'2:16 d'4:16 d'4:16\sf d'2:16 d'4:16 d'4:16\sf d'2:16
 d'4 d''2\sf( cis''4) d''4 d'\staccato ees'!\staccato ees'\staccato
 d'4\staccato cis''\sf( d'') ees'\staccato d'4\staccato cis''\sf( d'') ees'\staccato
 d'4 r r2 d4 r r2  d4 r r2 R1 R1 R1
 c'4\p\staccato r8\< a\staccato c'4\staccato r8 a\staccato\!
 c'8\staccato\> a\staccato c'8\staccato a\staccato c'8\staccato a\staccato c'8\staccato a\staccato\!
 g8\p bes bes bes bes2:8 bes2:8 bes2:8 bes2:8 bes2:8 bes2:8 bes2:8
 c'2:8 c'2:8 c'2:8 c'2:8 bes2:8 bes2:8 b2:8 b2:8 r8 c' c' c' r c' c' c' r d' d' d' r d' d' d' d'4 r r2 R1
 g1\p ~ g4 bes( aes g) f8 c' c' c' c'2:8 c'2:8 c'2:8 c'2:8 c'2:8 c'2:8 c'2:8 c'2:8 c'2:8 ees'2:8 ees'2:8
 r8 des' des' des' r des' des' des' r c' c' c' r g g g
 f8 aes aes aes aes2:8 aes2:8 aes2:8 aes2:8 aes2:8 aes2:8 aes2:8 aes2:8 aes2:8 aes2:8 aes2:8
 aes2:8 aes2:8 aes2:8 aes2:8 aes2:8 aes2:8 g!2:8 g2:8 g8 g' g' g' g'2:8 r8 f' f' f' r8 ees' ees' ees' d'4 r r2
 r2 a4\p r8 a b4 r r2 r2 a4\p r8 a b4 r g r r2 r4 r8 g8\staccato aes4\staccato r aes\staccato r
 r2 r4 r8 aes8\staccato a4\staccato r a\staccato r r2 r4 r8 a8\staccato bes4\staccato r bes\staccato r
 r2 r4 r8 bes\staccato b4\staccato r b\staccato r r2 r4 r8 b\staccato
 c'4\staccato r r r8 c'_\markup { \italic "decresc." } f'4 r r r8 f' g'4 r r r8 g' g4 r r r8 g
 c2\ff ees g4.\sf f8\staccato ees4\staccato d\staccato
 c4\staccato r8 g\staccato c'4\staccato r8 g\staccato c'4\staccato r r2 R1 R1 R1 R1
 g4\pp\staccato r8 g\staccato g4\staccato r8 g\staccato g4\staccato r r2 R1 R1
 f4\staccato r8 f\staccato f4\staccato r8 f\staccato f4\staccato r r2 g4 r r2 g4 r r2 r4 f' r ees'
 d'4 r4 r2 R1 R1 R1 g4^\markup { "pizz." } r r2 c'4 r r2 g'4 r r2 c'4 r r2 g4 r c' r g r c' r g r r2
 R1 R1 R1 c'4\p^\markup { "arco" } r g' r g' r r2 R1 R1 c'4 r c' r c' r c' r R1 R1
 c'8\p( g c' g) b( g f g) e( g e g) e( g e c) b( g b g) b( g b g) b( g b g) c'( g e c) c'2\sf ~ c'4 r8 e'8 c'2\sf ~ c'4 r8 a'8
 g'4\f g' <g f'> <g f'> <g f'>2( <g e'>4) r4 R1 R1 a'1\pp b' c'2( f' e' d') c'4 r r2 R1
 r2 r4 f'4 r e' r d' c' r r2 R1 R1 R1 bes!1\p ~ bes4 bes r aes r g r f' ees' g' r f' r ees' r d'
 c'4 r8 g\staccato c'4\staccato r r4 r8 g\staccato c'4\staccato r4 R1 R1 R1 R1 c'4\p r r2 c'4 r r2 R1 R1 R1
 d'1\p e'4 r r2 r4 r8 c'8\staccato e'4\staccato r8 e8\staccato f4\staccato r r2
 r4 r8 f'\staccato a'4\staccato r8 f\staccato fis4\staccato r r2 r4 r8 c'\staccato ees'!4\staccato r8 fis\staccato
 g4\staccato g r a r g r fis g r r2 R1 R1 R1 d'4\p r r2 R1 g4 r r2 R1 c'16\fp c' c' c' c'4:16 c'2:16 c'2:16 c'2:16
  c'2:16 c'2:16 c'16\fp f f f f4:16 f2:16 f2:16 f2:16 f16 f'_\markup { \italic "cresc." } f' f' g'4:16 f'4:16 ees'4:16
 d'16\f f' f' f' f'4:16 f'2:16 f'2:16 f'2:16 f'2:16 ees'4:16 d':16 c'16\ff c'' c'' c'' c''4:16 c''2:16 c''2:16 c''2:16
 g4.. g16 aes4.. aes16 g4.. g16 fis4.. fis16 g2\sf^\fermata r2^\fermata
 g1\pp bes1 a1 b1 g1 bes1 a1 b1 c'4 r r r8 c' aes!4 r r r8 aes f4 r r r8 f g4 r r r8 g
 c'16 g' g' g' g'4:16 g'2:16 aes'2:16 aes'2:16 aes'2:16 aes'2:16 f'2:16 f'2:16
 ees'16_\markup { \italic "poco cresc." } g' g' g' g'4:16 aes'2:16 aes'2:16 f'2:16
 ees'16 g' g' g' g'4:16 g'2:16 aes'2:16 f'2:16 ees'4 r r2 <g ees' c''>4 r r2
 <g ees' c''>4 r c' r g r ees r c4 r r r8 r16 c16\ff c4 r r r8 r16 c c1^\fermata \bar "|."
}


 bassi = {
 \set Staff.midiInstrument = "contrabass"
 \clef bass
 \key c \minor
 \time 4/4
 c2\p ees g4. f8\staccato ees4\staccato d\staccato
 c4\staccato r8 g,\staccato c4\staccato r8 g,\staccato c4 r4 r2
 R1 R1 R1 R1 c2\p( ees) aes1\sf f2( aes) des'1\sf b2( d'!) g'2.\sf f'4\staccato
 ees'4\staccato f'\staccato\ff g'\staccato g\staccato c'4 r r2 g1\p c'4 r r2 R1 R1
 bes,1\p ees4 r r2 R1 ees8\f ees ees ees ees ees ees ees ees ees ees ees ees ees ees ees
 ees8\sf ees ees ees ees ees ees ees ees ees ees ees ees ees ees ees
 ees8 ees ees ees ees ees ees ees ees ees ees ees ees ees ees ees
 d8\sf d d d d d d d d d d d d d d d
 des4\sf r r2 r4 des des des c r r2 r4 ces ces ces
 bes,4\staccato bes,\sf( c! d) ees\staccato ees\sf( f ges)
 f\staccato f\sf( bes aes) aes\staccato ges\sf( f ees)
 ees\staccato bes,\sf( c d) ees\staccato ees\sf( f ges)
 f\staccato f\sf( bes aes) aes\staccato ges\sf( f ees)
 bes,4 bes2\sf( a4 bes) bes,\staccato ces\staccato ces\staccato
 bes,4\staccato a\sf( bes) ces\staccato bes,\staccato a\sf( bes) ces\staccato bes, r r2 R1
 ees'4\p r aes r ees r r2 r4 bes bes bes ees' ees( ees' des') c'2( bes4) r aes2( g4) c
 f4 bes, ees aes, bes, bes bes, r ees2\pp( b,) c( g)
 aes4 aes, aes aes << { g4 f'\<( e' d'\!) c' } \\ { g4 c4\rest r2 c'4\p } >> r4 g r c r r2
 r4 g g g c' c( c' bes!) a2\sf( g4) r8 g f2\sf( e4) r8 f g4 g g, g,
 c4 c( c' bes!) aes!4\p\staccato aes,!\staccato g,\staccato g\staccato f\staccato f'\staccato
 ees!\staccato_\markup { \italic "cresc." } ees'!\staccato
 d\staccato d'\staccato g,\staccato g\staccato aes!\f\staccato f\staccato g\staccato g,\staccato
 c2\fp e g4. f8\staccato e4\staccato des\staccato c\staccato bes,\staccato aes,!\staccato g,\staccato
 f,4 r r2 R1 r4 f_\markup { \italic "cresc." } f f g\f r r2 R1
 r4 g g g aes\ff r f r g r g, r c r r2 R1 r2 f4\p r g4 r g, r c r r2 R1 R1
 f2\p ees4.( d8) d2 c4.( b,8) b,4_\markup { \italic "cresc." } r8 b,\staccato d4\staccato r
 r4 r8 bes!\staccato des'4\staccato r r8 a8\staccato c'4\staccato r8 aes\staccato c'4\staccato
 r8 g8\staccato c'4\staccato r8 g,8 g4\staccato c4 r r2 g4 r r2 c'4\pp r aes r f r g r
 c8 c c' c' aes_\markup { \italic "cresc." } aes fis fis g\f g g g g, g, g, g,
 c4\ff r r2 c2\ff ees g4.\sf f8\staccato ees4\staccato d\staccato
 c4 r8 g,\staccato c4\staccato r8 g,\staccato c4\staccato r r r8 g\staccato c'4\staccato r r2
 c4\ff\staccato r c\staccato r
 c2^\fermata r2 R1 R1 R1 R1 R1 R1 R1 R1 R1 R1
 c2\p( ees) aes1 f2( aes) des'1 b2( d'!) g2.( f4) ees r f r g r g, r c r r2
 g1\p c'4 r r2 R1 R1 bes,1\p ees4 r r2 R1 ees2:8\ff ees2:8 ees2:8 ees2:8 ees4 r r2 R1
 c8\ff c' c' c' c'2:8 c'2:8 c'2:8 ces'4 r r2 R1
 bes,4\p r d r ees r ges r f r aes r ges r ees r bes, r d r ees r ges r f r aes r ges r ees r bes, r r2
 bes4 r r2 bes4 r bes r bes r bes r bes,\staccato bes,\staccato r2 R1 R1 R1 R1 R1
 ees'4\p r bes r ees r r2 R1 R1 c'4 r bes r aes r g r R1 R1
 ees'4\p r bes r ees r r2 r4 bes bes bes ees' ees( ees' des') c'2\sf( bes4) r8 bes aes2\sf( g4) r8 aes
 bes4\f bes, bes, bes, ees bes, ees r R1 R1
 f4\pp r r2 bes,4 r r2 c4 r aes r bes r bes, r ees r r2 R1 r2 aes4\p r bes r bes, r ees r r2 R1 R1 R1
 des1\p( ges4) r ces r des r d r ees r aes, r bes, r bes, r
 ees4 r8 bes,\staccato ees4\staccato r r r8 bes,\staccato ees4\staccato r R1 R1 R1 R1
 ees4\p r r2 ees4 r r2 R1 R1 R1 aes1\p g4 r r2 r2 r4 r8 g8\staccato aes4\staccato r4 r2 r2 r4 r8 aes\staccato
 a4\staccato r r2 r2 r4 r8 a\staccato bes4\staccato r c' r bes r a r
 bes4 r r2 R1 R1 R1 bes4\p r r2 R1 bes,4 r r2 R1
 ees8\f ees ees ees ees2:8 ees8 ees ees ees ees ees ees ees ees ees ees ees c' c' c' c'
 aes8 aes aes aes bes bes bes bes ees4 ees' r c' r a r b r c' r aes! r fis r g c c' r cis'
 r4 d'4 ees' ees d\staccato d\sf( e fis) g\staccato g\sf( a bes) a\staccato a\sf( d' c') c'( bes\sf a g)
 fis\staccato d\sf( e fis) g\staccato g\sf( a bes) a\staccato a\sf( d' c') c'( bes\sf a g)
 d4 d'2\sf( cis'4) d'4 d\staccato ees!\staccato ees\staccato d\staccato cis'\sf( d') ees\staccato
 d4\staccato cis'\sf( d') ees\staccato
 d4 r r2 d4 r r2 d4 r r2 R1 R1 R1
 c4\p\staccato r8\< a,\staccato c4\staccato r8 a,\staccato\!
 c8\staccato\> a,\staccato c8\staccato a,\staccato c8\staccato a,\staccato c8\staccato a,\staccato\!
 g,4\p r r2 R1 << { g4\staccato g8\rest d\staccato g4\staccato g8\rest d\staccato g4\staccato r r2
 a4\staccato a8\rest d\staccato a4\staccato a8\rest d\staccato a4\staccato r r2
 bes4\staccato a8\rest g\staccato bes4\staccato a8\rest g\staccato b4\staccato r4 r2 } \\ { R1 R1 R1 R1 R1 R1 } >>
 << { c'4 } \\ { c'4 } >> r4 << { c'4 } \\ { c'4 } >> r4 << { d'4 } \\ { d'4 } >> r4 << { d4 } \\ { d4 } >> r4
 << { g4 } \\ { g4 } >> r4 r2 R1 c1\p ~ c1 f4 r8 c f4 r8 c f4 r r2 g4 r8 c g4 r8 c g4 r r2 aes4 r8 f aes4 r8 f a4 r r2
 bes4 r bes r c' r c r f4 r8 c f4 r8 c f4 r r2 c4 r8 aes, c4 r8 aes, c4 r r2 des4 r8 aes, des4 r8 aes, des4 r r2
 c4 r8 aes, c4 r8 aes, c4 r r2 des4 r r r8 des8 b,4 r r r8 b c'4 r r r8 c' f4 r8 f fis4 r8 fis g4 r r2
 r2 c4\p r8 c g,4 r r2 r2 c4\p r8 c b,4 r g, r r2 r4 r8 g,8\staccato aes,4\staccato r aes,\staccato r
 r2 r4 r8 aes,8\staccato a,4\staccato r a,\staccato r r2 r4 r8 a,8\staccato bes,4\staccato r bes,\staccato r
 r2 r4 r8 bes,\staccato b,4\staccato r b,\staccato r r2 r4 r8 b,\staccato
 c4\staccato r r r8 c_\markup { \italic "decresc." } f4 r r r8 f g4 r r r8 g g,4 r r r8 g,
 c2\ff ees g4.\sf f8\staccato ees4\staccato d\staccato
 c4\staccato r8 g,\staccato c4\staccato r8 g,\staccato c4\staccato r r2 R1 R1 R1 R1
 c4\pp\staccato r8 des\staccato c4\staccato r8 des\staccato c4\staccato r r2 R1 R1
 bes,4\staccato r8 ces\staccato bes,4\staccato r8 ces\staccato ces4\staccato r r2 b,4 r r2 c4 r r2 f4 r fis r
 g4 r4 r2 R1 R1 R1 g4^\markup { "pizz." } r r2 c'4 r r2 g4 r r2 c4 r r2 g,4 r c r g, r c r g, r r2
 R1 R1 R1 c'4\p^\markup { "arco" } r g r c r r2 R1 R1 a4 r g r f r e r R1 R1
 c'4\p r g r c r r2 r4 g g g c' c( c' bes) a2\sf( g4) r8 g8 f2\sf( e4) r8 f8 g4\f g g, g, c g, c r
 R1 R1 d'4\pp r r2 g4 r r2 a4 r f r g r g, r c r r2 R1
 r2 f4 r g r g, r c4 r r2 R1 R1 R1 bes,!1\p( ees4) r aes r bes r b r c' r f r g r g, r
 c4 r8 g,8\staccato c4\staccato r r4 r8 g,\staccato c4\staccato r R1 R1 R1 R1 c'4\p r r2 c'4 r r2 R1 R1 R1
 f'1\p e'4 r r2 r2 r4 r8 e\staccato f4\staccato r r2 r2 r4 r8 f\staccato fis4\staccato r r2 r2 r4 r8 fis\staccato
 g4\staccato r a r g r fis r g r r2 R1 R1 R1 g4\p r r2 R1 g,4 r r2 R1
 c2\fp e2 g4. f8\staccato e4\staccato des\staccato c\staccato bes,\staccato aes,!\staccato g,\staccato
 f,4 r r2 R1 r4 f4\< f f\! g4\f r r2 R1 r4 g4 g g
 aes2\ff ~ aes4.. aes16 g4.. g16 fis4.. fis16 g4.. g16 aes4.. aes16 g4.. g16 fis4.. fis16 g2\sf^\fermata r2^\fermata
 c4\pp r r2 R1 c4 r r2 R1 c4 r r2 R1 c4 r r2 R1 c4 r r r8 c' aes4 r r r8 aes f4 r r r8 f g4 r r r8 g
 c'4 r r8 c' c' c' aes4 r r8 aes aes aes f4 r r8 f f f g4 r r8 g g g
 c'4_\markup { \italic "poco cresc." } r8 c' aes4 r8 aes f4 r8 f g4 r8 g
 c'16 c' c' c' c'4:16 aes2:16 f2:16 g2:16 c4 r r2 c'4 r r2 c'4 r c' r g r ees r
 c4 r r r8 r16 c16\ff c4 r r r8 r16 c c1^\fermata \bar "|."
}

\header {
  title = "Piano Concerto No. 3, I. Allegro con brio"
  composer = "Ludwig van Beethoven"
  opus = "Op. 37"
  source = "Mutopia Project (Stelios Samelis), after Breitkopf & Härtel, 1862-1865"
  copyright = "Public domain"
}

\score {

 <<

 \context StaffGroup = "firstsystem" <<

 \context Staff = "one" \with { instrumentName = "Flauti" midiInstrument = "flute" } {
 \flauti
}

 \context Staff = "two" \with { instrumentName = "Oboi" midiInstrument = "oboe" }  {
 \oboi
 }

 \context Staff = "three" \with { instrumentName = "Clarinetti in B♭" midiInstrument = "clarinet" } {
 \transposition bes'
 \clarinetti
}

 \context Staff = "four" \with { instrumentName = "Fagotti" midiInstrument = "bassoon" } {
 \fagotti
 }

 \context Staff = "five" \with { instrumentName = "Corni in E♭" midiInstrument = "french horn" }  {
 \transposition ees
 \cornies 
 }

 \context Staff = "six" \with { instrumentName = "Trombe in C" midiInstrument = "trumpet" }  {
 \trombe
 }

 \context Staff = "seven" \with { instrumentName = "Timpani in C–G" midiInstrument = "timpani" } {
 \timpani
 }
 >>

 \context PianoStaff <<

 \context Staff = "eight" \with { instrumentName = "Pianoforte" midiInstrument = "acoustic grand" }  {
 \pianoone
 }

 \context Staff = "nine" \with { midiInstrument = "acoustic grand" }  {
 \pianotwo
 }
>>

 \context StaffGroup = "secondsystem" <<

 \context Staff = "ten" \with { instrumentName = "Violino I" midiInstrument = "violin" }  {
 \violinoone
 }

 \context Staff = "eleven" \with { instrumentName = "Violino II" midiInstrument = "violin" }  {
 \violinotwo
 }

 \context Staff = "twelve" \with { instrumentName = "Viola" midiInstrument = "viola" }  {
 \viola
 }

 \context Staff = "thirteen" \with { instrumentName = "Bassi" midiInstrument = "contrabass" }  {
 \bassi
 }
>>

 >>

 \layout {
   \context {
   \Staff
   \override VerticalAxisGroup.minimum-Y-extent = #'(-5.0 . 5.0)
   fontSize = #-1
   }
 }

 
  \midi {
    \tempo 4 = 132
    }



}

\paper {
 line-width = 18.0\cm
}
