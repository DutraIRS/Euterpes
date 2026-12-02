\version "2.16.2"

%#(set-global-staff-size 16)








 flauti = {
% \set Staff.instrumentName = "Flauti."
 \set Staff.midiInstrument = "flute"
 \override MultiMeasureRest #'expand-limit = 1
 \compressFullBarRests
 \clef treble
 \key c \minor
 \time 2/4
 \override Score.MetronomeMark #'transparent = ##t
 \tempo 2 = 96
 \once \override TextScript #'padding = #2.5
 \repeat volta 2 {
 r2%^\markup { \bold "Allegro con brio." } 
r2^\fermata R2*2 r2^\fermata 
R2*12
 r8 
 <d''' g'''>8_\markup { \dynamic p \italic "cresc." }[ <d''' g'''> <d''' f'''>]
 <c''' ees'''>4\f r << { c'''4 } \\ { c'''4 } >> r4 <b'' g'''> r4^\fermata
 r8 << { aes''8[ aes'' aes''] f''2~ f''2^\fermata } \\ { aes''8\ff[ aes'' aes''] f''2~ f''2 } >>
 R2*14 % R2 R2 R2
% R2 R2 R2 R2
% R2 R2 R2 R2
% R2 R2
 << { c'''4\sf g''4\rest c'''4\sf g''4\rest c'''4\sf g''4\rest c'''4\sf g''4\rest } \\ { R2*4 } >> <b'' d'''>4\sf r4
 <c''' ees'''>2\f~ <c''' ees'''>~ <c''' ees'''>~ <c''' ees'''> <d''' f'''>2~ <d''' f'''>~ <d''' f'''>~ <d''' f'''>4 <c''' ees'''>4
 <c''' ees'''>2\ff~ <c''' ees'''>~ <c''' ees'''>~ <c''' ees'''> <a'' ges'''>4 r4 R2 << { bes''4 } \\ { bes''4 } >> r4
 R2*12 % R2 R2 R2
% R2 R2 R2 R2
% R2 R2 R2 R2 
<< { bes''4\p( ees''' d''' ees''' f''' c''') c'''( bes'') } \\ { R2*4 } >>
 R2*16 % R2 R2 R2
% R2 R2 R2 R2
% R2 R2 R2 R2
% R2 R2 R2 R2
 << {  ees'''4\<( f''' ges''' f''' ges''' aes'''\!) } \\ { R2*3 } >>
 <bes'' f'''>2\ff~ <bes'' f'''>4 <bes'' f'''> <bes'' g'''!>4 r <bes'' f'''> r <bes'' ees'''> r <c''' ees'''> r <bes'' ees'''> r <bes'' d'''> r
 <bes'' f'''>2\ff~ <bes'' f'''>2 <bes'' g'''>4 <bes'' g'''> r <bes'' d'''> r <bes'' ees'''> r <aes'' ees'''> r <bes'' ees'''> r <bes'' d'''>
 <bes'' ees'''>8 << { g'''8[ g''' g'''] ees''' bes''[ bes'' bes''] g'' ees''[ ees'' ees''] bes'2~ bes'8 g'''8[ g''' g''']
 ees'''8 bes''[ bes'' bes''] g'' ees''[ ees'' ees''] bes'2~ bes'4 } \\
 { g'''8[ g''' g'''] ees''' bes''[ bes'' bes''] g'' ees''[ ees'' ees''] bes'2~ bes'8 g'''8[ g''' g''']
 ees''' bes''[ bes'' bes''] g'' ees''[ ees'' ees''] bes'2~ bes'4 } >> r4
 r8 << { bes''8[ bes'' bes''] bes''4 } \\ { bes''8[ bes'' bes''] bes''4 } >> r4 r8 <f'' d'''>8[ <f'' d'''> <f'' d'''>] <g'' ees'''>4 r4 R2*2 }

 R2*3 r2^\fermata
 R2*24 % R2 R2 R2
% R2 R2 R2 R2
% R2 R2 R2 R2

% R2 R2 R2 R2
% R2 R2 R2 R2
% R2 R2 R2 R2
 << { f''8\rest d'''8\p[ d''' c'''] bes''2 a''8[ d''' d''' c'''] bes''2 a''2 bes''2~ bes''8[ g'' a'' bes''] c'''4 f''4\rest
 f''8\rest fis''[ a'' bes''] c'''4 f''4\rest f''8\rest a''8[ bes'' c'''] d'''4 f''4\rest f''8\rest g''8[ bes'' c'''] d'''4 f''4\rest
 f''8\rest bes''8_\markup { \italic "cresc." }[ c''' d'''] } \\ {
 R2*15 % R2 R2 R2
% R2 R2 R2 R2
% R2 R2 R2 R2
% R2 R2 R2
 } >>
 <a'' ees'''>2\f~ <a'' ees'''>2 <a'' ees'''>4 r r8 <g'' e'''>8[ <g'' e'''> <g'' e'''>] <g'' e'''>2~ <g'' e'''>2 <g'' e'''>4 r
 \set crescendoText = \markup { \italic "piu f" } %\set crescendoSpanner = #'dashed-line
 r8 <bes'' d'''>8\cresc[ <bes'' d'''> <bes'' d'''>] <bes'' d'''>4 r r <cis'' cis'''>8 <cis'' cis'''>
 <cis'' cis'''>4 <d'' d'''>8 <d'' d'''> <d'' d'''>4\! r
 R2*6
 r4 << { d'''8[ d'''] } \\ { d'''8[ d'''] } >> <d''' g'''>4 r
 R2*6
r4 <b'' d'''>8 <b'' d'''> <c''' e'''>8 << { c'''8[ c''' c'''] f''2 g'' } \\ { c'''8\ff[ c''' c'''] f''2 g'' } >> R2*2
 << { f''2 g'' } \\ { f''2 g'' } >> R2*2 << { f''2 ges'' } \\ { f''2 ges'' } >>
 R2*2 << { a''2 bes'' } \\ { a''2 bes'' } >>
 R2 << { ces'''2_\markup { \italic "dimin." } } \\ { R2 } >> R2 << { des'''2 } \\ { R2 } >> R2
 << { des'''2\p } \\ { R2 } >> R2 << { des'''2_\markup { \italic "sempre più"  \dynamic p } } \\ { R2 } >> R2 << { des'''2 } \\ { R2 } >> R2
 << { d'''!2\pp } \\ { R2 } >> R2 << { d'''2 } \\ { R2 } >> R2 << { d'''2 } \\ { R2 } >> R2 << { d'''2 } \\ { R2 } >>
 r8 << { d'''8[ d''' d'''] } \\ { d'''8\ff[ d''' d'''] } >> <b'' d'''>2 <c''' d'''> <a'' d'''>2~ <a'' d'''>2
 << { d'''2\pp } \\ { R2 } >> R2 << { d'''2 } \\ { R2 } >> R2 << { d'''2 } \\ { R2 } >> R2 << { d'''2 } \\ { R2 } >> R2
 r8 <aes'' aes'''>8\ff[ <aes'' aes'''> <aes'' aes'''>] <f'' f'''>2~ <f'' f'''>8 <aes'' aes'''>8[ <aes'' aes'''> <aes'' aes'''>]
 <f'' f'''>2~ <f'' f'''>8 <aes'' aes'''>8[ <aes'' aes'''> <aes'' aes'''>] <f'' f'''> <aes'' aes'''>8[ <aes'' aes'''> <aes'' aes'''>]
 <f'' f'''>8[ <aes'' aes'''>8 <aes'' aes'''> <aes'' aes'''>] <f'' f'''> <g'' g'''>[ <g'' g'''> <g'' g'''>] <ees''' g'''>2^\fermata
 r8 <f''' g'''>8[ <f''' g'''> <f''' g'''>] <d''' g'''>2~ <d''' g'''>2^\fermata
 R2*7
 << { f'2~ f'2 ees'4 } \\ { f'2\p~ f'2 ees'4 } >> r4 
R2*4 <fis'' c'''>2_\markup { \italic "cresc." }

 \cadenzaOn
 <g'' b''>4\f 
%s4 s2 s2
 r4^\fermata
% s2 s4 \cadenzaOff \bar "|"
s2*4    \cadenzaOff
s2
 R2*14 % R2 R2 R2
% R2 R2 R2 R2
% R2 R2 R2 R2
% R2 R2
 << { c'''4\sf f''4\rest c'''\sf f''\rest c'''\sf f''\rest c'''\sf f''\rest } \\ { R2*4 } >> <b'' d'''>4\sf r4
 <c''' ees'''>2\f~ <c''' ees'''>~ <c''' ees'''>~ <c''' ees'''> <d''' f'''>2~ <d''' f'''>~ <d''' f'''>~ <d''' f'''>4 <c''' ees'''>
 <c''' fis'''>2\ff~ <c''' fis'''>~ <c''' fis'''>~ <c''' fis'''> <c''' fis'''>4 r
 R2 <g'' g'''>4 r4 
 R2*8
   << { g''4\p( c''' b'' c''' d''' a'') a''4( g'') } \\ { R2*4 } >>
 R2*4
 << { g''4( c''' b'' c''' d''' a'') a''4( g'') } \\ { R2*4 } >> R2*2 << { bes''!4( c''' bes'' a'') } \\ { R2*2 } >>
 R2*2 << { c'''4( d''' c''' b'') } \\ { R2*2 } >> 
R2*7
 << {  aes'''4\cresc( g''' fis''' g''') a'''( g''' fis''' g''') a'''( g''' fis''' g''' fis''' g''' fis''' g'''\!) } \\
 { R2*8
 } >> <f'''! g'''>2\ff~ <f''' g'''>4 <f''' g'''> <e''' g'''>4 r <b'' g'''> r <c''' g'''> r
 <c''' a'''>4 r <e''' g'''> r << { g'''8([ fis''' g''' fis''']) } \\ { b''4 b'4\rest } >> <f'''! g'''>2~ <f''' g'''>
 <e''' g'''>4 <e''' g'''> r <b'' g'''> r <c''' g'''> r <d''' f'''> r <e''' g'''> r <d''' g'''>
 << { c'''8 e'''[ e''' e'''] c''' g''[ g'' g''] e'' c''[ c'' c''] g'2~ g'8 e'''8[ e''' e'''] c'''8 g''[ g'' g''] e'' c''[ c'' c''] g' } \\
 { c'''8 e'''[ e''' e'''] c''' g''[ g'' g''] e'' c''[ c'' c''] g'2~ g'8 e'''8[ e''' e'''] c'''8 g''[ g'' g''] e'' c''[ c'' c''] g' } >>
 <d'' g''>8[ <d'' g''> <d'' g''>] <e'' g''>4 r r8 <d'' g''>8[ <d'' g''> <d'' g''>] <e'' g''>4 r
 r8 <d'' b''>[ <d'' b''> <d'' b''>] <e'' c'''> <c'' c'''>[ <c'' c'''> <c'' c'''>] <c'' c'''>2~ <c'' c'''>2:8
 <c'' c'''>2~ <c'' c'''>2:8 <c'' c'''>2~ <c'' c'''>2:8 <c'' c'''>2
 <aes'' des'''>2~ <aes'' des'''>~ <aes'' des'''>~ <aes'' des'''> <aes'' des'''>4 r4 R2*3 r8 <c''' ees'''>\ff[ <c''' ees'''> <c''' ees'''>] <c''' ees'''>2~ <c''' ees'''>2~ <c''' ees'''>2~ <c''' ees'''>2
 <c''' ees'''>4 r4 r8 << { c'''8[ c''' c'''] ees'''4 } \\ { c'''8[ c''' c'''] ees'''4 } >> r4 R2*3 <b'' f'''>2~ <b'' f'''>
 R2*2 <b'' f'''>2~ <b'' f'''> R2*2
 << { ees'''4 f''' d''' ees''' c''' d''' bes'' c''' aes'' bes'' g'' aes'' f'' g'' g'' g'' g'' g'' g'' c''' c''' c''' c''' } \\
 { R2*6 f''4 g'' g'' g'' g'' g'' g'' c''' c''' c''' c''' } >> <b'' f'''>4 <c''' f'''> <b'' f'''> <c''' f'''> <d''' f'''>
 <c''' ees'''>2~ <c''' ees'''> <c''' f'''>~ <c''' f'''> <c''' g'''>~ <c''' g'''> <c''' f'''>~ <c''' f'''> <d''' f'''> <d''' g'''>
 <ees''' g'''>4\staccato r <ees''' aes'''>\staccato r <d''' aes'''>\staccato r <d''' aes'''>\staccato r
 <d''' g'''>\staccato r <d''' g'''>\staccato r
 << { c'''2 d'''4\staccato ees'''\staccato f'''( d''') } \\ { c'''2\ff d'''4 ees''' f''' d''' } >> R2*2
 <f'' f'''>4\staccato <g'' g'''>\staccato <aes'' aes'''>( <f'' f'''>)
 R2*2 <a'' c'''>4\staccato <b'' d'''>\staccato <c''' ees'''>( <g'' c'''>) 
R2*2
 <a'' c'''>4\staccato <b'' d'''>\staccato
 <c''' ees'''>( <bes''! d'''> <aes''! c'''> <g'' bes''> <f'' aes''> <ees'' g''>)
 R2
 <f'' aes''>4\sf( <ees'' g''>) <f''' aes'''>( <ees''' g'''>) r4 <c''' g'''> r <d''' g'''>
 R2*3 << { aes''4( g'') } \\ { aes''4( g'') } >> R2 <f''' aes'''>4( <ees''' g'''>)
 r4 <ees''' g'''> r <d''' g'''> << { c'''4 } \\ { c'''4 } >> r4 r8 <d''' g'''>[ <d''' g'''> <d''' g'''>]
 << { g'''2~ g'''2~ g'''2~ g'''2 } \\ { d'''2~ d'''4( ees''' f''' d''' ees''' f''') } >>
 <ees''' g'''>4 r r8 <g'' g'''>[ <g'' g'''> <g'' g'''>] <g'' g'''>2:8 <g'' g'''>2:8 <ees''' g'''>2\ff^\fermata
 r8 <f''' g'''>[ <f''' g'''> <f''' g'''>] <d''' g'''>2~ <d''' g'''>2^\fermata
 R2*8
 r8 <b'' d'''>[ <b'' d'''> <b'' d'''>] <c''' ees'''>4 r r8 <b'' d'''>[ <b'' d'''> <b'' d'''>] <c''' ees'''>4 r
 r8 <b'' d'''>[ <b'' d'''> <b'' d'''>] <c''' ees'''>4 <d''' g'''> <ees''' g'''> <d''' g'''>
 <ees''' g'''>4 <d''' g'''> <ees''' g'''> <d''' g'''> <ees''' g'''> r <g'' b''> r <g'' c'''> r \bar "|."
}



 oboi = {
 \set Staff.instrumentName = "Oboi."
 \set Staff.midiInstrument = "oboe"
 \clef treble
 \key c \minor
 \time 2/4
 \repeat volta 2 {
 R2 r2^\fermata R2 R2 r2^\fermata R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2 R2 r8 <d'' g''>8_\markup { \dynamic p \italic "cresc." }[ <d'' g''> <d'' f''>]
 <c'' ees''>4\f r <c'' fis''> r <b' g''> r^\fermata
 r8 << { aes''8[ aes'' aes''] f''2~ f''2^\fermata } \\ { aes''8\ff[ aes'' aes''] f''2~ f''2 } >>
 R2 R2 R2 R2 R2 R2 R2 << { f''8\rest f''8\p[ f'' f''] ees''4 e''4\rest } \\ { R2 R2 } >> R2 R2
 <ees'' g''>2_\markup { \italic "cresc." }~ <ees'' g''>4 r4 <f'' aes''>4\sf r4
 <e'' g''>4\sf r <f'' aes''>\sf r <g'' bes''>\sf r <f'' aes''>\sf r <f'' aes''>\sf r
 <ees'' g''>2\f~ <ees'' g''>~ <ees'' g''>~ <ees'' g''> <f'' g''>2~ <f'' g''>~ <f'' g''>~ <f'' g''>4 <ees'' g''>4
 <ees'' ges''>2\ff~ <ees'' ges''>~ <ees'' ges''>~ <ees'' ges''> <ees'' ges''>4 r R2 <bes' f''>4 r
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 << {  c'''2\cresc ~ c'''2 bes''2~ bes''2 a''2~ a''~ a''~ a''~ a''4 a''4 a'' a''\!} \\ { R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 } >>
 <f'' aes''!>2\ff~ <f'' aes''>4 <f'' aes''> <ees'' g''>4 r << { aes''4 } \\ { aes''4 } >> r <ees'' bes''>4 r <ees'' c'''> r <ees'' g''> r
 <d'' f''> r <f'' aes''>2\ff~ <f'' aes''> <ees'' g''>4 <ees'' g''> r <d'' f''> r <ees'' g''> r <ees'' f''> r <ees'' g''> r <d'' f''>
 <ees'' g''>8 << { g''8[ g'' g''] ees'' bes''[ bes'' bes''] g'' ees''[ ees'' ees''] bes'2~ bes'8 g''8[ g'' g'']
 ees''8 bes''[ bes'' bes''] g'' ees''[ ees'' ees''] bes'2~ bes'4 } \\
 { g''8[ g'' g''] ees'' bes''[ bes'' bes''] g'' ees''[ ees'' ees''] bes'2~ bes'8 g''8[ g'' g'']
 ees'' bes''[ bes'' bes''] g'' ees''[ ees'' ees''] bes'2~ bes'4 } >> r4
 r8 <d'' f''>[ <d'' f''> <d'' f''>] <ees'' g''>4 r4 r8 <f'' bes''>8[ <f'' bes''> <f'' bes''>] <ees'' g''>4 r4 R2 R2 }

 R2 R2 R2 r2^\fermata R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 << { f''8\rest fis''8\p[ fis'' a''] g''2 fis''8[ fis'' fis'' a''] g''2 fis''2 g''2~ g''8 f''8\rest f''4\rest } \\ { R2 R2 R2 R2 R2 R2 R2 } >>
 <c'' fis''>4 r R2 <c'' fis''>4 r R2 <g' g''>4 r R2 <d'' g''>4 r
 << { f''8\rest g''8_\markup { \italic "cresc." }[ a'' bes''] } \\ { R2 } >> <fis'' a''>2\f~ <fis'' a''>2 <fis'' a''>4 r
 r8 <g'' bes''>8[ <g'' bes''> <g'' bes''>] <g'' bes''>2~ <g'' bes''>2 <g'' bes''>4 r
 \set crescendoText = \markup { \italic "più" \dynamic f } %\set crescendoSpanner = #'dashed-line
 r8 <g'' bes''>8\cresc[ <g'' bes''> <g'' bes''>] <g'' bes''>4 r r4 <g'' bes''>8 <g'' bes''> <g'' bes''>4 <d'' a''>8 <d'' a''> <d'' a''>4\! r4
 R2 R2 R2 R2 R2 r4 << { fis''8[ fis''] fis''4 } \\ { fis''8[ fis''] fis''4 } >> <fis'' a''>8 <fis'' a''> <g'' b''>4 r R2 R2
 R2 R2 R2 r4 << { f''8 f'' f''4 } \\ { f''8 f'' f''4 } >> r4 r8 <c'' c'''>8\ff[ <c'' c'''> <c'' c'''>]
 << { f''2 g'' } \\ { f''2 g'' } >> R2 R2 <f' f''>2 <g' g''>2 R2 R2 << { f''2 ges'' } \\ { f''2 ges'' } >> R2 R2 << { a''2 bes'' } \\ { a''2 bes'' } >>
 R2 R2 R2 R2 R2 R2 R2 << { a''2_\markup { \italic "sempre più" \dynamic p } } \\ { R2 } >> R2 << { a''2 } \\ { R2 } >> R2
 << { a''2\pp } \\ { R2 } >> R2 << { a''2 } \\ { R2 } >> R2 << { a''2 } \\ { R2 } >> R2 << { a''2 } \\ { R2 } >>
 r8 <d'' d'''>8\ff[ <d'' d'''> <d'' d'''>] <b' b''>2 <c'' c'''> <a' a''>~ <a' a''>
 << { aes''!2\pp } \\ { R2 } >> R2 << { aes''2 } \\ { R2 } >> R2 << { aes''2 } \\ { R2 } >> R2 << { aes''2 } \\ { R2 } >> R2
 r8 << { aes''8[ aes'' aes''] f''2~ f''8 aes''8[ aes'' aes''] f''2~ f''8 aes''[ aes'' aes''] f'' aes''[ aes'' aes''] f''[ aes'' aes'' aes''] } \\
 { aes''8\ff[ aes'' aes''] f''2~ f''8 aes''8[ aes'' aes''] f''2~ f''8 aes''[ aes'' aes''] f'' aes''[ aes'' aes''] f''[ aes'' aes'' aes''] } >>
 <f' f''>8 <g' g''>[ <g' g''> <g' g''>] <ees'' g''>2^\fermata r8 <f'' g''>[ <f'' g''> <f'' g''>] <d'' g''>2~ <d'' g''>2^\fermata
 R2 << { c''2\p~ c''2~ c''2~ c''2 d''2~ d''2~ d''2~ d''2 ees''2( d'' c'' b'4 c''8 d'') ees''2_\markup { \italic "cresc." }( c''2) } \\
 { R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 } >>

% \cadenzaOn 
 << {
   \cadenzaOn
   g''2\f^\fermata\> %\set fontSize = #-2 
  
   f''4^\markup { \fontsize #-1 \bold "Adagio" }_( ees''\! d''2 ees''16[ d'' c'' d'']
   f''4 ees'' d''4^\fermata) 
   %\set fontSize = #0
   \cadenzaOff
   s2
  } \\ {
   %\cadenzaOn
%     s2 s2 s2
   \cadenzaOn
   r2_\fermata %s2
   s2*4
   \cadenzaOff
   s2
  } >> %\bar "|"
 %\cadenzaOff

 R2 <d'' f''>2\p~ <d'' f''>~ <d'' f''> <c'' ees''>4 r4 R2
 << { b''2_\markup { \italic "cresc." }~ b''2 c'''4\f g''4\rest } \\ { R2 R2 R2 } >> R2 <f'' aes''>4\f
 r4 r8 <ees'' g''>[ <ees'' g''> <ees'' g''>] <ees'' g''>4 r <f'' aes''>\sf r <e'' g''>\sf r <f'' aes''>\sf r
 <g'' bes''>4\sf r <f'' aes''>\sf r <f'' aes''>\sf r <ees'' g''>2\f~ <ees'' g''>~ <ees'' g''>~ <ees'' g''>
 <f'' g''>2~ <f'' g''>2~ <f'' g''>2~ <f'' g''>4 <ees'' g''> <fis'' a''>2\ff~ <fis'' a''>~ <fis'' a''>~ <fis'' a''>
 <fis'' a''>4 r R2 <d'' g''>4 r R2 R2 R2
 R2 R2 R2 R2 R2 \set doubleSlurs = ##t <c'' e''>2\p( <d'' f''>) <b' f''>2( <c'' e''>) R2 R2 R2 R2
 <c'' e''>2( <d'' f''>) <b' f''>2( <c'' e''>) \set doubleSlurs = ##f
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 <g'' b''>2\ff~ <g'' b''>4 <g'' d'''> <g'' c'''>4 r <f'' g''> r <c'' g''> r
 <d'' c'''>4 r <e'' c'''> r <d'' b''> r <f'' d'''>2~ <f'' d'''>2 <e'' c'''>4 <e'' c'''> r4 <d'' b''> r <e'' c'''> r <d'' c'''>
 r4 <e'' c'''> r <d'' b''>
 <e'' c'''>8 << { e''8[ e'' e''] c'' g''[ g'' g''] e'' c''[ c'' c''] g'2~ g'8 e''[ e'' e''] c'' g''[ g'' g''] e'' c''[ c'' c''] g' } \\
 { e''8[ e'' e''] c'' g''[ g'' g''] e'' c''[ c'' c''] g'2~ g'8 e''[ e'' e''] c'' g''[ g'' g''] e'' c''[ c'' c''] g' } >>
 <b' d''>8[ <b' d''> <b' d''>] <c'' e''>4 r r8 <b' d''>[ <b' d''> <b' d''>] <c'' e''>4 r r8 <d'' g''>[ <d'' g''> <d'' g''>]
 <e'' g''>8 <c'' c'''>[ <c'' c'''> <c'' c'''>] <c'' c'''>2~ <c'' c'''>2:8 <c'' c'''>2~ <c'' c'''>2:8 <c'' c'''>2~ <c'' c'''>2:8
 <c'' c'''>2 << { des'''4( aes'')~ aes''2~ aes''2~ aes''2 } \\ { des''2~ des''2~ des''2~ des''2 } >> <des'' aes''>4 r R2
 R2 R2 r8 <ees'' a''>8\ff[ <ees'' a''> <ees'' a''>] <ees'' a''>2~ <ees'' a''>~ <ees'' a''>~ <ees'' a''> <ees'' a''>4 r
 r8 << { c''8[ c'' c''] ees''4 } \\ { c''8[ c'' c''] ees''4 } >> r4 R2 R2 R2 <f'' b''>2~ <f'' b''> R2 R2 <f'' b''>2~ <f'' b''>
 R2 R2 R2 R2 <c'' c'''>4 <d'' d'''> <bes' bes''> <c'' c'''> <aes' aes''> <bes' bes''>
 <g' g''>4 << { aes''4 f'' ees'' d'' ees'' f'' ees'' f'' g'' aes'' g'' aes'' } \\
 { aes''4 f'' ees'' d'' ees'' f'' ees'' f'' g'' aes'' g'' aes'' } >> <b' f''>4 <c'' f''> <b' f''> <c'' f''> <d'' f''>
 <c'' ees''>2~ <c'' ees''> <c'' f''>~ <c'' f''> <c'' g''>~ <c'' g''> <c'' aes''>( <c'' f''>) <b' f''> <d'' g''>
 <ees'' g''>4\staccato r <ees'' c'''>\staccato r <aes'' c'''>\staccato r <aes'' c'''>\staccato r <g'' c'''>\staccato r
 <g'' b''>\staccato r <c'' c'''>2\ff <c'' c'''>4\staccato <c'' c'''>\staccato <c'' c'''>2 R2 R2
 <c'' c'''>4\staccato <c'' c'''>\staccato <c'' c'''>2
 R2 R2 <g' g''>4\staccato <g' g''>\staccato <g' g''>2 R2 R2 <g' g''>4\staccato <g' g''>\staccato <g' g''>2
 <aes'' c'''>4( <g'' bes''> <f'' aes''> <ees'' g''>) R2 <f'' aes''>4\sf( <ees'' g''>) <f'' c'''>( <ees'' c'''>)
 r4 <ees'' c'''> r <d'' b''> R2 R2 R2 <f'' aes''>4( <ees'' g''>) R2 <f'' c'''>4( <ees'' c'''>)
 r4 <ees'' c'''> r <d'' b''> <ees'' c'''>4 r r8 <d'' b''>[ <d'' b''> <d'' b''>]
 <d'' b''>2~ <d'' b''>4( <ees'' c'''> <f'' d'''> <d'' b''> <ees'' c'''> <f'' d'''>) <ees'' c'''> r4
 r8 << { g''8[ g'' g''] g''2:8 g''2:8 } \\ { g''8[ g'' g''] g''2:8 g''2:8 } >> <ees'' g''>2\ff^\fermata
 r8 <f'' g''>[ <f'' g''> <f'' g''>] <d'' g''>2~ <d'' g''>2^\fermata R2 R2 R2
 << { f''4\rest aes''4\p( g''2) } \\ { R2 R2 } >> R2 R2
 << { f''4\rest aes''4^\p( g''8) } \\ { R2 f'8\rest } >> <d'' g''>8[ <d'' g''> <d'' g''>] <ees'' g''>4 r
 r8 <d'' b''>[ <d'' b''> <d'' b''>] <ees'' c'''>4 r r8 <d'' b''>[ <d'' b''> <d'' b''>]
 <ees'' c'''>4 <d'' b''> <ees'' c'''> <d'' b''> <ees'' c'''> <d'' b''> <ees'' c'''> <d'' b''>
 <ees'' c'''>4 r <d'' b''> r <ees'' c'''> r \bar "|."
}



clarinetti = {
 \set Staff.instrumentName = "Clarinetti in B."
 \set Staff.midiInstrument = "clarinet"
 \clef treble
 \key d \minor
 \time 2/4
 \repeat volta 2 {
 r8 << { a'8[ a' a'] f'2^\fermata } \\ { a'8\ff[ a' a'] f'2 } >> r8 << { g'8[ g' g'] e'2~ e'2^\fermata } \\ { g'8[ g' g'] e'2~ e'2 } >>
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 r8 <a cis'>8[ <cis' e'>_\markup {  \dynamic p\italic "cresc." } <e' a'>]
 <f' a'>4\f r <d' gis'> r <cis' e'>4 r4^\fermata
 r8 << { bes'8[ bes' bes'] g'2~ g'2^\fermata } \\ { bes'8\ff[ bes' bes'] g'2~ g'2 } >>
 R2 R2 R2 R2 R2 R2 R2 << { e''8\rest e''8\p[ e'' e''] d''4 e''4\rest } \\ { R2 R2 } >> R2 R2 R2 R2 <g' bes'>4\sf r4
 <fis' a'>4\sf r <g' bes'>\sf r <a' c''>\sf r <g' bes'>\sf r <e' g'>\sf r
 <f' a'>2\f~ <f' a'>~ <f' a'>~ <f' a'> <e' g'>2~ <e' g'>~ <e' g'>~ <e' g'>4 <d' f'>4
 <aes' f''>2\ff~ <aes' f''>~ <aes' f''>~ <aes' f''> <aes' f''>4 r R2 << { c''4 } \\ { c''4 } >> r4
 R2 R2 R2 R2 R2 R2 R2 R2 << { c''4\p( f'' e'' f'' g'' d'') d''( c'') } \\ { R2 R2 R2 R2 } >> R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2  <d'' f''>2\cresc ~ <d'' f''>~ <d'' f''> <c'' f''>~ <c'' f''> <b' f''>~ <b' f''>~ <b' f''>~ <b' f''>~ <b' f''>4 <b' f''>
 <b' f''>4 <b' f''>\!
 <bes'~ c''>2\ff~ <bes' c''>4 <g' c''> <a' c''>4 r <bes' c''> r <a' c''> r <g' d''> r <a' c''> r
 <g' c''>8 <b' b''>([ <c'' c'''> <b' b''>] <c'' c'''>\ff[ <b' b''> <c'' c'''> <b' b''>])
 <c'' c'''>8\staccato[ <d'' d'''>\staccato <c'' c'''>\staccato <bes'! bes''!>\staccato] <a' a''>4 <a' a''>
 r4 <g' e''> r <a' f''> r <g' bes'> r <f' a'> r <g' e''>
 <a' f''>8 << { a''8[ a'' a''] e''8 } \\ { a''8[ a'' a''] e''8 } >> <c'' c'''>8[ <c'' c'''> <c'' c'''>] <a' a''>8 <f' f''>[ <f' f''> <f' f''>]
 <c' c''>2~ <c' c''>8 << { a''8[ a'' a''] e''8 } \\ { a''8[ a'' a''] e''8 } >> <c'' c'''>8[ <c'' c'''> <c'' c'''>]
 <a' a''>8 <f' f''>[ <f' f''> <f' f''>] <c' c''>2~ <c' c''>4 r4 r8 <g' e''>8[ <g' e''> <g' e''>] <a' f''>4 r
 r8 <e'' g''>8[ <e'' g''> <e'' g''>] <a' f''>4 r R2 R2 }

 r8 << { c''8[ c'' c''] a'2~ a'2~ a'2^\fermata } \\ { c''8\ff[ c'' c''] a'2~ a'2~ a'2 } >>
 R2 r8 << { ees''8[ ees'' ees''] d''2~ d''2~ d''2~ d''8 ees''8[ ees'' ees''] d''2~ d''2~ d''2 d''2~ d''2~ d''2~ d''2~ d''4 } \\
 { ees''8\p[ ees'' ees''] d''2~ d''2~ d''2~ d''8 ees''8[ ees'' ees''] d''2~ d''2~ d''2 bes'2( a'2 bes'2 a'2 bes'4) } >> r4
 R2 R2 R2 <d'' f''>2\p( <cis'' e''> <d'' f''> <cis'' e''> <d'' f''>4) r R2 R2
 r8 <gis' e''>8\p[ <gis' e''> <b' d''>] <a' c''>2 <gis' b'>8[ <gis' e''> <gis' e''> <b' d''>] <a' c''>2 <gis' b'>2
 << { c''2~ c''8[ a' b' c''] d''4 } \\ { a'2~ a'8 c'8\rest c'4\rest gis'4 } >> r4 << { f''8\rest gis'8[ b' c''] d''4 } \\ { R2 gis'4 } >> r4
 << { f''8\rest b'8[ c'' d''] } \\ { R2 } >> <a' e''>4 r << { e''8\rest a'8[ c'' d''] } \\ { R2 } >> <a' e''>4 r4
 r8 <a' c''>8_\markup { \italic "cresc." }[ <b' d''> <c'' e''>] <gis' b'>2\f~ <gis' b'>2 <gis' b'>4 r
 r8 <a' c''>8[ <a' c''> <a' c''>] <a' c''>2~ <a' c''>2 <a' c''>4 r
 \set crescendoText = \markup { \italic "piu f" } %\set crescendoSpanner = #'dashed-line
 r8 <a' c''>\cresc[ <a' c''> <a' c''>] <a' c''>4 r r4 <a' c''>8 <a' c''> <a' c''>4 <e' b'>8 <e' b'> <e' b'>4\! r R2 R2 R2 R2
 r4 << { d''8[ d''] d''4 } \\ { d''8[ d''] d''4 } >> r4 r <gis' b'>8 <gis' b'> <a' cis''>4 r R2 R2
 R2 R2 r4 << { cis''8 cis'' cis''4 } \\ { cis''8 cis'' cis''4 } >> r4 r4 <cis'' e''>8 <cis'' e''>
 <d'' fis''>8 <d'' d'''>\ff[ <d'' d'''> <d'' d'''>] <g' g''>2 <a' a''> R2 R2 <g' g''>2 <a' a''>
 R2 R2 <bes' d''>2 <aes' ees''> R2 R2 <b' f''>2 <c'' ees''>
 R2 << { des''2_\markup { \italic "dimin." } } \\ { R2 } >> R2 <bes' ees''>2 R2 <b' ees''>2 R2
 <b' ees''>2_\markup { \italic "sempre più"  \dynamic p } R2 <b' ees''>2 R2 <b' e''!>2\pp R2 <b' e''>2 R2 <b' e''>2
 R2 <b' e''>2 r8 << { e''8[ e'' e''] cis''2 d''2 b'~ b' } \\ { e''8\ff[ e'' e''] cis''2 d''2 b'~ b' } >>
 <bes'! e''>2\pp R2 <bes' e''>2 R2 <bes' e''>2 R2 <bes' e''>2 R2
 r8 <bes' bes''>8\ff[ <bes' bes''> <bes' bes''>] <g' g''>2~ <g' g''>8 <bes' bes''>8[ <bes' bes''> <bes' bes''>]
 <g' g''>2~ <g' g''>8 <bes' bes''>8[ <bes' bes''> <bes' bes''>] <g' g''> <bes' bes''>[ <bes' bes''> <bes' bes''>]
 <g' g''>[ <bes' bes''> <bes' bes''> <bes' bes''>] <g' g''>[ <a' a''> <a' a''> <a' a''>]
 <f' f''>2^\fermata r8 <g' g''>[ <g' g''> <g' g''>] <e' e''>2~ <e' e''>2^\fermata R2 R2 R2 <f' a'>2\p~ <f' a'>2
 <e' a'>4 r4 R2 <e' a'>2~ <e' a'>2 <f' a'>4 r4 R2 R2 R2 R2 <d' gis'>2_\markup { \italic "cresc." }

 \cadenzaOn
 <cis' a'>4\f 
%s4 s2 s2
 r4^\fermata %s2 s4 \cadenzaOff \bar "|"
s2*4    \cadenzaOff
s2
 R2 R2 R2 R2 R2 R2 << { cis''2_\markup { \italic "cresc." }~ cis''2 d''4\f e''4\rest } \\ { R2 R2 R2 } >>
 R2 R2 R2 R2 <g' bes'>4\sf r <fis' a'>\sf r <g' bes'>\sf r <a' c''>\sf r <g' bes'>\sf r <e' g'>\sf r
 <f' a'>2\f~ <f' a'>~ <f' a'>~ <f' a'> <e' g'>2~ <e' g'>~ <e' g'>~ <e' g'>4 <d' f'>
 <gis' f''>2\ff~ <gis' f''>~ <gis' f''>~ <gis' f''> <b' f''>4 r R2 <cis'' e''>4 r R2 R2 R2
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 << { c''4\p( d'' c'' b') } \\ { R2 R2 } >> R2 R2
 << { d''4( e'' d'' cis'') } \\ { R2 R2 } >> R2 R2 R2 R2 R2  <bes' bes''>4\cresc( <a' a''> <g' g''> <a' a''>)
 <bes' bes''>( <a' a''> <gis' gis''> <a' a''>) <b' b''>( <a' a''> <gis' gis''> <a' a''>)
 <b' b''>( <a' a''> <gis' gis''> <a' a''> <gis' gis''> <a' a''> <gis' gis''> <a' a''>\!)
 <g''! a''>2\ff~ <g'' a''>4 <e'' a''> <fis'' a''>4 r <cis'' g''> r <d'' fis''> r <d'' e''> r <d'' fis''> r <cis'' e''> r
 <e'' g''>2~ <e'' g''>2 <d'' fis''>4 <d'' fis''> r4 <cis'' e''> r <d'' fis''> r <d'' e''> r <d'' fis''> r <cis'' e''>
 <fis' d''>8 <fis' fis''>[ <fis' fis''> <fis' fis''>] <d' d''> <a' a''>[ <a' a''> <a' a''>] <fis' fis''> <d' d''>[ <d' d''> <d' d''>]
 <a a'>2~ <a a'>8 <fis' fis''>[ <fis' fis''> <fis' fis''>] <d' d''> <a' a''>[ <a' a''> <a' a''>]
 <fis' fis''> <d' d''>[ <d' d''> <d' d''>] <a a'> <a' cis''>[ <a' cis''> <a' cis''>] <a' d''>4 r r8 <a' cis''>[ <a' cis''> <a' cis''>]
 <a' d''>4 r r8 <cis'' e''>[ <cis'' e''> <cis'' e''>] <d'' fis''>8 <d' d''>[ <d' d''> <d' d''>]
 <d' d''>2~ <d' d''>2:8 <d' d''>2~ <d' d''>2:8 <d' d''>2~ <d' d''>2:8 <d' d''>2
 <bes' ees''>2~ <bes' ees''>2~ <bes' ees''>2~ <bes' ees''>2 <bes' ees''>4 r
 r8 << { g'8[ g' g'] bes'4 } \\ { g'8\p[ g' g'] bes'4 } >> r4 R2 r8 <b' d''>\ff[ <b' d''> <b' d''>]
 <b' d''>2~ <b' d''>~ <b' d''>~ <b' d''> <b' d''>4 r r8 <d' d''>[ <d' d''> <d' d''>] <f' f''>4 r R2 R2 R2
 << { bes''!2~ bes''4 a''4 } \\ { cis''2~ cis''2 } >> R2 R2 << { bes''!2~ bes''4 a''4 } \\ { cis''2~ cis''2 } >> R2 R2
 << { f''4 g'' e'' f'' d'' e'' c'' d'' bes' c'' a' bes' g' } \\ { f''4 g'' e'' f'' d'' e'' c'' d'' bes' c'' a' bes' g' } >>
 <f' a'>4 <e' a'> <f' a'> <g' a'> <f' a'> <g' a'> <a' d''> <bes' d''> <a' d''> <bes' d''> <cis' cis''>
 <d' d''>4 <cis' cis''> <d' d''> <e' e''> <f' d''>2~ <f' d''> <g' d''>2~ <g' d''> <a' d''>~ <a' d''> <bes' d''>( <g' d''>)
 <g' cis''>2 <a' cis''> <a' d''>4\staccato r <bes' d''>\staccato r <bes' d''>\staccato r <d'' e''>\staccato r
 <d'' e''>\staccato r <cis'' e''>\staccato r << { d''2 e''4\staccato f''\staccato g''( e'') } \\ { d''2\ff e''4 f'' g'' e'' } >>
 R2 R2 << { g''4\staccato a''\staccato bes''( g'') } \\ { g''4 a'' bes'' g'' } >>
 R2 R2 <b' d''>4\staccato <cis'' e''>\staccato <d'' f''>( <a' d''>) R2 R2
 <b' d''>4\staccato <cis'' e''>\staccato <d'' f''>( <c''! e''> <bes'! d''> <a' c''> <g' bes'> <f' a'>) R2
 <d' d''>4 <d' d''> <g'' bes''>( <f'' a''>) r4 <d'' f''> r <cis'' a''>
 R2 R2 R2 <d' d''>4 <d' d''> R2 <g' bes'>4( <f' a'>) r <f'' a''> r <e'' a''> << { d''4 } \\ { d''4 } >> r4
 r8 <cis'' e''>[ <cis'' e''> <cis'' e''>]
 <cis'' e''>2~ <cis'' e''>4( <d'' f''> <e'' g''> <cis'' e''> <d'' f''> <e'' g''>) <d'' f''>4 r
 r8 <a' a''>[ <a' a''> <a' a''>] <a' a''>2:8 <a' a''>2:8 <f' f''>2\ff^\fermata
 r8 <g' g''>[ <g' g''> <g' g''>] <e' e''>2~ <e' e''>2^\fermata R2
 << { f''4\rest bes'4\p( a' f'' d''2)~ d''4 f''4\rest f''4\rest bes'4( a' f'' d''2)~ d''8 } \\
 { R2 R2 R2 R2 R2 R2 R2 e'8\rest } >> <cis'' e''>8\ff[ <cis'' e''> <cis'' e''>] <d'' f''>4 r
 r8 <cis'' e''>[ <cis'' e''> <cis'' e''>] <d'' f''>4 r
 r8 <cis'' e''>[ <cis'' e''> <cis'' e''>] <d'' f''>4 <cis'' e''> <d'' f''> <cis'' e''> <d'' f''> <cis'' e''>
 <d'' f''>4 <cis'' e''> <d'' f''>4 r <cis'' e''> r << { d''4 } \\ { d''4 } >> r4 \bar "|."
}



 fagotti = {
 \set Staff.instrumentName = \markup { \center-align { "Fagotti." } }
 \set Staff.midiInstrument = "bassoon"
 \clef bass
 \key c \minor
 \time 2/4
 \repeat volta 2 {
 R2 r2^\fermata R2 R2 r2^\fermata R2
 << { c'2~ c'~ c'~ c' b~ b~ b~ b c' b c' b8[ b b b] c'4 } \\
 { c'2\p~ c'~ c'~ c' b~ b~ b~ b c' b c' b8_\markup { \italic "cresc." }[ b b b] c'4\f  } >> r4
 << { aes,4 } \\ { aes,4 } >> r << { g,4 } \\ { g,4 } >> r4^\fermata
 r8 << { aes,8[ aes, aes,] f,2~ f,2^\fermata } \\ { aes,8\ff[ aes, aes,] f,2~ f,2 } >>
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 \clef tenor <ees' g'>2_\markup { \italic "cresc." }~ <ees' g'>4 r4
 \clef bass << { b4 } \\ { b4\sf } >> r4
 <c bes!>4\sf r <c aes>\sf r <c e>\sf r <c f>\sf r <c c'>\sf r <c ees>2\f~ <c ees>~ <c ees>~ <c ees>
 <b, d>2~ <b, d>~ <b, d>~ <b, d>4 <c ees>4 <ees a>2\ff~ <ees a>~ <ees a>~ <ees a> <ees a>4 r R2 <d f>4 r
 R2 R2 R2 R2 R2 R2 R2 R2
 \set doubleSlurs = ##t <g bes>2\p( <f aes>) <bes, f>( <ees g>) <g bes>2\p( <f aes>) <bes, f>( <ees g>)
 <g bes>( <e g>) <c e>( <f aes>) <aes des'>( <g bes>) <ees! g>( <aes c'>) <aes, aes>2 \set doubleSlurs = ##f
  <a, a>2\cresc ~ <a, a> <bes, bes>~ <bes, bes> <ces ces'>~ <ces ces'>
 <c! c'!>2~ <c c'>~ <c c'>4 <c c'> <c c'> <c c'>\!
 <d d'>2\ff~ <d d'>4 <d f> <ees g> r <f aes> r <g bes> r <aes c'> r << { bes4 } \\ { bes4 } >> r
 << { bes,4 } \\ { bes,4 } >> r4 \clef tenor <f' aes'>2\ff~ <f' aes'>4 <bes f'> <ees' g'> <ees' g'>
 r4 <bes f'> r <bes ees'> \clef bass r4 <aes c'> r <g bes> r <bes, bes>
 <ees ees'>8 \clef tenor << { g'8[ g' g'] ees'8 } \\ { g'8[ g' g'] ees'8 } >>
 \clef bass << { bes8[ bes bes] g ees[ ees ees] bes,2~ bes,8 } \\ { bes8[ bes bes] g ees[ ees ees] bes,2~ bes,8 } >>
 \clef tenor << { g'8[ g' g'] ees'8 } \\ { g'8[ g' g'] ees'8 } >>
 \clef bass << { bes8[ bes bes] g ees[ ees ees] bes,2~ bes,4 } \\ { bes8[ bes bes] g ees[ ees ees] bes,2~ bes,4 } >> r4
 r8 <bes d'>8[ <bes d'> <bes d'>] <bes ees'>4 r r8 << { bes,8[ bes, bes,] ees4 } \\ { bes,8[ bes, bes,] ees4 } >> r4 R2 R2 }

 R2 \clef tenor << { g'2~ g'2~ g'2^\fermata } \\ { g'2\ff~ g'2~ g'2 } >>
 \clef bass R2 <f f'>2\p~ <f f'>~ <f f'>~ <f f'> <e e'>2~ <e e'>~ <e e'>~ <e e'> <f f'>2( <e e'> <f f'> <e e'> <f f'>4) r4
 R2 R2 R2 \clef tenor <c' ees'>2\p( <b d'> <c' ees'> <b d'> <c' ees'>4) r4
 r8 << { ees'8[ ees' d'] c'[ c' c' bes] a s8 s4 } \\
 {  ees'8\<[ ees' d'] c'[ c' c' bes\!] a8\p[ <fis d'> <fis d'> <a c'>] } >> <g bes>2
 <fis a>8[ <fis d'> <fis d'> <a c'>] <g b>2 <fis a> <g b>4 r4
 \clef bass << { a8\rest g8[ a bes] c'4 a4\rest a8\rest fis8[ a bes] c'4 a4\rest a8\rest a8[ bes c']
 d'4 a4\rest a8\rest g8[ bes c'] d'4 a4\rest } \\ { g,2:8 a,2~ a,2:8 a,2~ a,2:8 bes,2~ bes,2:8 bes,2 } >>
 r8 <g bes>8_\markup { \italic "cresc." }[ <a c'> <bes d'>] <fis a>2\f~ <fis a>2 <fis a>4 r
 r8 <cis cis'>8[ <cis cis'> <cis cis'>] <cis cis'>2~ <cis cis'>2 <cis cis'>4 r
 \set crescendoText = \markup { \italic "piu f" } %\set crescendoSpanner = #'dashed-line
 r8 <d d'>\cresc[ <d d'> <d d'>] <d d'>4 r r4 <e e'>8 <e e'> <e e'>4 <fis fis'>8 <fis fis'> <fis fis'>4\! r R2 R2 R2
 r4 << { fis'8 fis' fis'4 } \\ { fis'8 fis' fis'4 } >> r4 R2 r4 <d d'>8 <d d'> <g, g>4 r R2 R2
 r4 << { b8 b b4 } \\ { b8 b b4 } >> r4 R2 R2 R2 r8 << { c'8[ c' c'] } \\ { c'8\ff[ c' c'] } >> <aes c'>2 <bes des'>
 R2 R2 <aes c'>2 <bes des'> R2 R2 <aes c'>2 <bes des'> R2 R2 <c' ees'>2 <des' f'>
 R2 \clef tenor <ees' ges'>2_\markup { \italic "dimin." } R2 <f' aes'>2 R2 <fis' a'>2\p R2
 <fis' a'>2_\markup { \italic "sempre più"  \dynamic p } R2 <fis' a'>2 R2 <fis' a'>2\pp R2 <fis' a'>2 R2 <fis' a'>2 R2 <fis' a'>2
 r8 \clef bass <d d'>8\ff[ <d d'> <d d'>] <b, b>2 <c c'> <a, a>~ <a, a> <b f'>2\pp R2 <b f'>2 R2 <b f'>2 R2 <b f'>2
 r8 <aes, aes>\ff[ <aes, aes> <aes, aes>] <f, f>2~ <f, f>8 <aes, aes>[ <aes, aes> <aes, aes>]
 <f, f>2~ <f, f>8 <aes, aes>[ <aes, aes> <aes, aes>] <f, f>8 <aes, aes>[ <aes, aes> <aes, aes>]
 <f, f>8 <aes, aes>[ <aes, aes> <aes, aes>] <f, f> <aes, aes>[ <aes, aes> <aes, aes>]
 <f, f> <g, g>[ <g, g> <g, g>] <ees, ees>2^\fermata r8 <f, f>[ <f, f> <f, f>] <d, d>2~ <d, d>2^\fermata R2
 <c c'>2\p~ <c c'>2~ <c c'>4 <c c'>4( <ees ees'> <c c'>) <b, b>2~ <b, b>2~ <b, b>4 <g, g>4( <b, b> <g, g>)
 <c c'>2 <b, b> <c c'> <g, g> <c c'>2_\markup { \italic "cresc." } <aes, aes>2

 \cadenzaOn 
<g, g>4\f %s4 s2 s2 
r4^\fermata% s2 s4 \cadenzaOff \bar "|"
s2*4    \cadenzaOff
s2
 R2 R2 R2 R2 R2 \clef tenor << { d'2~ d'2~ d'2 c'4 } \\ { d'2_\markup { \italic "cresc." }~ d'2~ d'2 c'4\f } >> r4
 r8 <f' aes'>[ <f' aes'> <f' aes'>] <f' aes'>4 r r8 <ees' g'>[ <ees' g'> <ees' g'>]
 <ees' g'>4 r \clef bass << { b4 } \\ { b4\sf } >> r4 <c bes!>4\sf r <c aes>\sf r <c e>\sf r <c f>\sf r <c c'>\sf r
 <c ees>2\f~ <c ees>~ <c ees>~ <c ees> <b, d>2~ <b, d>~ <b, d>~ <b, d>4 <c ees>
 <c' ees'>2\ff~ <c' ees'>~ <c' ees'>~ <c' ees'> <c' ees'>4 r R2 <b d'>4 r
 r8 \clef tenor << { g'8[ g' g'] c'2 d'2 g2~ g2~ g2~ g2~ g2 } \\ { g'8\ff[ g' g'] c'2\sf d'2\sf g2\sf\>~ g2\!\p~ g2~ g2~ g2 } >>
 \set doubleSlurs = ##t <e' g'>2( <d' f'>) <g d'>( <c' e'>) \clef bass <e g>2( <d f>) <g, d>( <c e>)
 \clef tenor <e' g'>2( <d' f'>) <g d'>( <c' e'>) \clef bass <g bes!>2( <e g>) << { e2( f) } \\ { c2( f) } >>
 \set doubleSlurs = ##f <a c'>2( <fis a>) << { fis2( g) } \\ { d2( g) } >>
  <aes,! aes>2\cresc~ <aes, aes>2~ <aes, aes>2 <b, b>2~ <b, b>2\!
  <d d'>2\cresc ~ <d d'>2~ <d d'>2~ <d d'>2 <d d'>2~ <d d'> <d d'>2~ <d d'>~ <d d'>2~ <d d'>\!
 \clef tenor <d' f'>2\ff~ <d' f'>4 <b f'> <c' e'>4 r <b f'> r <c' e'> r
 \clef bass <f f'>4 r <g g'> r <g, g> r <b, d>2~ <b, d>2 <c e>4 <c e> r4 <d f> r <e g> r <f a> r <g c'> r <g b>
 <g c'>8 <e e'>[ <e e'> <e e'>] <c c'> <g g'>[ <g g'> <g g'>] <e e'> <c c'>[ <c c'> <c c'>]
 <g, g>2~ <g, g>8 << { e'8[ e' e'] c' } \\ { e'8[ e' e'] c' } >> <g g'>8[ <g g'> <g g'>] <e e'> <c c'>[ <c c'> <c c'>]
 <g, g>8 <b d'>[ <b d'> <b d'>] <c' e'>4 r4 r8 <b d'>[ <b d'> <b d'>] <c' e'>4 r4 r8 <g d'>[ <g d'> <g d'>]
 <c c'>2:8 <c c'>2~ <c c'>2:8 <c c'>2~ <c c'>2:8 <c c'>2~ <c c'>2:8 <c c'>8 <f aes>[ <f aes> <f aes>]
 <f aes>2~ <f aes>~ <f aes>~ <f aes> <f aes>4 r4 r8 \clef tenor << { f'8[ f' f'] aes'4 } \\ { f'8\p[ f' f'] aes'4 } >> r4 R2
 r8 \clef bass <fis a>8\ff[ <fis a> <fis a>] <fis a>2~ <fis a>~ <fis a>~ <fis a>~ <fis a>4 r
 r8 \clef tenor c'8[ c' c'] ees'4 r r8 g'8\f[ g' g'] ees'2 f' d'~ d'8[ g' g' g'] ees'2 f' d'~ d'8[ g' g' g']
 ees'4 f' d' ees' c' d' bes c' \clef bass aes bes g aes f g ees f
 d4 c b, c d c d e f e f g <aes, aes> <g, g> <a, a> <b, b> <c c'>2~ <c c'> <aes,! aes!>~ <aes, aes>
 <ees, ees>~ <ees, ees> <f, f> <ees, ees> <d, d> <f, f>
 <ees, ees>4\staccato r <c, c>\staccato r <f, f>\staccato r <d, d>\staccato r <g, g>\staccato r
 << { g,4\staccato } \\ { g,4 } >> r4 <c c'>2\ff <d d'>4\staccato <ees ees'>\staccato <f f'>( <d d'>) R2 R2
 <f f'>4\staccato <g g'>\staccato <aes aes'>( <f f'>)
 R2 R2 <a c'>4\staccato <b d'>\staccato <c' ees'>( <g c'>) R2 R2
 <a c'>4\staccato <b d'>\staccato <c' ees'>( <g d'> <aes! c'> <ees bes> <f aes> <c g>) R2
 <f aes>4\sf( <c g>) <f aes>( < ees g>) r4 <c' ees'> r <b d'>
 R2 R2 R2 <f aes>4( <ees g>) R2 <f aes>4( <ees g>) r4 <g c'> r <g b> <c c'>4 r
 r8 \clef tenor <d' f'>8[ <d' f'> <d' f'>] <d' f'>2~ <d' f'>4( <c' ees'> <b d'> <d' f'> <c' ees'> <b d'>) <c' ees'>4 r
 \clef bass r8 <g, g>[ <g, g> <g, g>] <g, g>2:8 <g, g>2:8 <ees, ees>2\ff^\fermata
 r8 <f, f>[ <f, f> <f, f>] <d, d>2~ <d, d>2^\fermata
 \clef tenor << { e'4\rest g'4\p( ees'2)~ ees'2~ ees'2~ ees'4 g'4( ees'2)~ ees'2~ ees'2~ ees'8 } \\
 { R2 R2 R2 R2 R2 R2 R2 R2 d8\rest } >> <b d'>8[ <b d'> <b d'>] <c' ees'>4 r r8 <b d'>[ <b d'> <b d'>] <c' ees'>4 r
 r8 <b d'>[ <b d'> <b d'>] <c' ees'>4 <b d'> <c' ees'> <b d'> <c' ees'> <b d'> <c' ees'> <b d'>
 <c' ees'>4 r \clef bass <g b> r <c c'> r \bar "|."
}



cornies = {
 \set Staff.instrumentName = "Corni in Es."
 \set Staff.midiInstrument = "english horn"
 \clef treble
 \key c \major
 \time 2/4
 \repeat volta 2 {
 R2 r2^\fermata R2 R2 r2^\fermata R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 r8 << { e''8[ e'' e''] e''4 } \\ { e''8_\markup {  \dynamic p \italic "cresc." }[ e'' e''] e''4\f } >> r4 <c' c''>4 r <e' e''> r4^\fermata
 r8 << { f''8[ f'' f''] d''2~ d''2^\fermata } \\ { f''8\ff[ f'' f''] d''2~ d''2 } >>
 R2 R2 R2 R2 R2 R2 R2 r8 <e' e''>8\p[ <e' e''> <e' e''>] <e' e''>4 r4 <d'' f''>2~ <d'' f''>4 r4 R2 R2 R2
 R2 R2 R2 R2 <d'' f''>4\sf r <c'' e''>2\f~ <c'' e''>~ <c'' e''>~ <c'' e''> <d'' e''>~ <d'' e''>~ <d'' e''>~ <d'' e''>4 <c'' e''>
 <c'' ees''>2\ff~ <c'' ees''>~ <c'' ees''>~ <c'' ees''> <c'' ees''>4 r R2 <g' d''>4 r
 r8 g''8\ff[ g'' g''] c''2\sf d''2\sf g'2\sf\>~ g'2\!\p~ g'2~ g'2~ g'2~ g'2~ g'2~ g'2~ g'2~ g'2~ g'2~ g'2~ g'2
 R2 R2 R2 R2 R2 R2 R2 R2 <c' c''>2\p~  <c' c''>2\cresc ~ <c' c''>~ <c' c''>~ <c' c''>~
 <c' c''>~ <c' c''>~ <c' c''>~ <c' c''>~ <c' c''>4 <c' c''> <c' c''> <c' c''>\!
 <g' d''>2\ff~ <g' d''>4 <g g'> <g g'> r <g g'> r <g g'> r <c' c''> r <c'' e''> r <g' d''>
 <g g'>4~ <g g'>2\ff~ <g g'>2~ <g g'>4 <g g'> r4 <g g'> r <c' c''> r <c' c''> r <c' c''> r <g g'>
 <c' c''>4 r r8 <g' g''>[ <g' g''> <g' g''>] <e' e''> <c' c''>[ <c' c''> <c' c''>] <g g'>2~ <g g'>4 r
 r8 <g' g''>8[ <g' g''> <g' g''>] <e' e''> <c' c''>[ <c' c''> <c' c''>] <g g'>2~ <g g'>4 r
 r8 <g g'>[ <g g'> <g g'>] <c' c''>4 r r8 <g' d''>[ <g' d''> <g' d''>] <c' c''>4 r R2 R2 }

 r8 << { g''8[ g'' g''] e''2~ e''2~ e''2^\fermata } \\ { g''8\ff[ g'' g''] e''2~ e''2~ e''2 } >>
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 r4 << { c''4 d'' dis'' } \\ {  c''4\< d'' dis''\! } >>
 <e' e''>2\p~ <e' e''>~ <e' e''>~ <e' e''>~ <e' e''>~ <e' e''>4 r R2 R2
 R2 R2 R2 R2 R2 r8 <e' e''>8\p[ <e' e''> <e' e''>] <e' e''>4 r4 r8 <c' c''>[ <c' c''> <c' c''>] <c' c''>4 r4
 r8 <c' c''>[ <c' c''> <c' c''>] <c' c''>4 r4 r8 <e' e''>8[ <e' e''> <e' e''>] <e' e''>4 r
 r8 <e' e''>_\markup { \italic "cresc." }[ <e' e''> <e' e''>] <e' e''>4 <e' e''>4
 <c' c''>2\f~ <c' c''>2 <c' c''>4 r r8 <e' e''>8[ <e' e''> <e' e''>] <e' e''>2~ <e' e''>2 <e' e''>4 r
 \set crescendoText = \markup { \italic "piu f" } %\set crescendoSpanner = #'dashed-line
 r8 <e' e''>\cresc[ <e' e''> <e' e''>] <e' e''>4\! r4 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 r4 << { d''8 d'' d''4 } \\ { d''8 d'' d''4 } >> r4 R2 r4 << { e''8 e'' e''4 } \\ { e''8 e'' e''4 } >> r4
 << { d''2 e'' } \\ { d''2 e'' } >> R2 R2 << { d''2 e'' } \\ { d''2 e'' } >> R2 R2
 << { d''2 ees'' } \\ { d''2 ees'' } >> R2 R2 << { d''2 d'' } \\ { d''2 d'' } >>
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 <d'' f''>2\pp R2 <d'' f''>2 R2 <d'' f''>2 R2 r8
 << { f''8[ f'' f''] d''2~ d''8 f''8[ f'' f''] d''2~ d''8 f''8[ f'' f''] d''4 f'' d'' f'' d'' f'' d''8 e''[ e'' e''] c''2^\fermata } \\
 { f''8\ff[ f'' f''] d''2~ d''8 f''8[ f'' f''] d''2~ d''8 f''8[ f'' f''] d''4 f'' d'' f'' d'' f'' d''8 e''[ e'' e''] c''2 } >>
 r8 <e' e''>[ <e' e''> <e' e''>] <e' e''>2~ <e' e''>2^\fermata R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2

 \cadenzaOn % s2 s2 s2 
r2^\fermata %\cadenzaOff \bar "|"
s2*4    \cadenzaOff
s2
 R2 R2 R2 R2 R2 << { d''2~ d''2~ d''2 c''4 } \\ { d''2_\markup { \italic "cresc." }~ d''2~ d''2 c''4\f } >> r4
 r8 <d'' f''>8[ <d'' f''> <d'' f''>] <d'' f''>4 r r8 <c'' e''>[ <c'' e''> <c'' e''>]
 <c'' e''>4 r R2 R2 R2 R2 R2 <d'' f''>4\f r4 <c'' e''>2\f~ <c'' e''>~ <c'' e''>~ <c'' e''>
 <d'' e''>2~ <d'' e''>~ <d'' e''>~ <d'' e''>4 <c'' e''> <c' c''>2\ff~ <c' c''>~ <c' c''>~ <c' c''> <c' c''>4 r R2
 <e' e''>4 r R2 R2 R2 e'2\sf\>~ e'2\!\p~ e'2~ e'2~ e'2~ e'~ e'~ e'~ e'~ e'~ e'~ e'~ e'~ e'~ e'~ e' R2
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2 R2 r4 << { d''4 } \\ { d''4 } >> r4 << { d''4 } \\ { d''4 } >> r4 << { d''4 } \\ { d''4 } >> r4 << { d''4 } \\ { d''4 } >>
 << { e''2~ e''4 e'' e''4 } \\ { e''2\ff~ e''4 e'' e''4 } >> r4 <d'' e''>4 r << { e''4 } \\ { e''4 } >> r4
 << { d''4 } \\ { d''4 } >> r4 << { e''4 } \\ { e''4 } >> r4 << { e''4 } \\ { e''4 } >> r4 <e' e''>2~ <e' e''>2
 <e' e''>4 <e' e''> r <e' e''> r <e' e''> r4 << { d''4 } \\ { d''4 } >> r4 << { e''4 } \\ { e''4 } >>
 r4 << { e''4 e''4 } \\ { e''4 e''4 } >> r4 R2 R2 r8 << { e''8[ e'' e''] e''4 } \\ { e''8[ e'' e''] e''4 } >> r4 R2 R2
 r8 << { e''8[ e'' e''] e''4 } \\ { e''8[ e'' e''] e''4 } >> r4 r8 <e' e''>8[ <e' e''> <e' e''>] <e' e''>4 r4
 r8 <e' e''>[ <e' e''> <e' e''>] << { e''4 } \\ { e''4 } >> r4 R2 << { d''4 } \\ { d''4 } >> r4 R2
 << { e''4 } \\ { e''4 } >> r4 R2 << { f''4 } \\ { f''4 } >> r4 R2 <d'' f''>2~ <d'' f''>~ <d'' f''>~ <d'' f''> <d'' f''>4 r4
 r8 << { d''8[ d'' d''] f''4 } \\ { d''8\p[ d'' d''] f''4 } >> r4 R2
 r8 << { c''8[ c'' c''] c''2~ c''~ c''~ c'' c''4 } \\ { c''8\ff[ c'' c''] c''2~ c''~ c''~ c'' c''4 } >> r4 R2 R2 R2 R2 R2
 << { f''2~ f''4 e''4 } \\ { d''2~ d''2 } >> R2 R2 << { f''2~ f''4 e''4 } \\ { d''2~ d''2 } >> R2 R2 R2 R2 R2 R2
 << { f''4 g'' e'' f'' d'' } \\ { f''4 g'' e'' f'' d'' } >> r4 r4 << { c''4 d'' } \\ { c''4 d'' } >> r4
 r4 << { e''4 f'' e'' f'' e'' } \\ { e''4 f'' e'' f'' e'' } >> r4 << { e''4 } \\ { e''4 } >> <d'' e''>4 <d'' e''>
 << { c''2~ c'' d''~ d'' e''~ e'' f'' d''4 d'' d''2 e'' e''4\staccato } \\ { c''2~ c'' d''~ d'' e''~ e'' f'' d''4 d'' d''2 e'' e''4 } >> r4
 << { f''4\staccato } \\ { f''4 } >> r4 <d'' f''>4\staccato r <d'' f''>\staccato r << { e''4\staccato } \\ { e''4 } >> r4
 << { e''4\staccato } \\ { e''4 } >> r4 R2 R2 R2 R2 R2 R2 R2
 R2 R2 << { e''4 e'' e''2 } \\ { e''4 e'' e''2 } >> R2 R2 << { e''4 e'' e''2 } \\ { e''4 e'' e''2 } >>
 << { c''4 c'' d'' } \\ { c''4 c'' d'' } >> <c' c''>4 R2 <d'' f''>4\sf( <c'' e''>) <d'' f''>( <c'' e''>)
 r4 << { c''4 } \\ { c''4 } >> r4 << { e''4 } \\ { e''4 } >>
 R2 R2 <d'' f''>4( <c'' e''>) <d'' f''>( <c'' e''>) <d'' f''>( <c'' e''>) <d'' f''>( <c'' e''>)
 r4 << { e''4 } \\ { e''4 } >> r4 << { e''4 } \\ { e''4 } >> <c'' e''>4 r4 R2 R2 R2
 r4 <d'' e''>4 <c'' e''> <d'' e''> << { c''4 } \\ { c''4 } >> r4
 r8 << { e''8[ e'' e''] e''2:8 e''2:8 c''2:8^\fermata } \\ { e''8[ e'' e''] e''2:8 e''2:8 c''2:8\ff } >>
 r8 << { e''8[ e'' e''] e''2~ e''2^\fermata } \\ { e''8[ e'' e''] e''2~ e''2 } >> R2 R2 R2 R2 R2 R2 R2
 R2 r8 << { e''8[ e'' e''] e''4 } \\ { e''8\ff[ e'' e''] e''4 } >> r4
 r8 << { e''8[ e'' e''] e''4 } \\ { e''8\ff[ e'' e''] e''4 } >> r4
 r8 << { e''8[ e'' e''] e''4 e'' e'' e'' e'' e'' e'' e'' e'' } \\
 { e''8\ff[ e'' e''] e''4 e'' e'' e'' e'' e'' e'' e'' e'' } >> r4 << { e''4 } \\ { e''4 } >> r4 << { e''4 } \\ { e''4 } >> r4 \bar "|."
}



 trombec = {
 \set Staff.instrumentName = "Corni in Es."
 \set Staff.midiInstrument = "english horn"
 \clef treble
 \key c \major
 \time 2/4
 \repeat volta 2 {
 R2 r2^\fermata R2 R2 r2^\fermata R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 r8 <g g'>8_\markup {  \dynamic p \italic "cresc." }[ <g g'> <g g'>] <c' c''>4\f r <c' c''> r <g g'> r4^\fermata
 R2 R2 r2^\fermata R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2 R2 <c' c''>4\f r <c' c''>\f r R2 R2 r4 <c' c''>8 <c' c''> <g g'>4 r R2 R2
 r4 <c' c''>8 <c' c''> <c' c''>2\ff~ <c' c''>~ <c' c''>~ <c' c''> <c' c''>4 r R2 R2
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 << { f''2~ f''4 } \\ { f''2\ff~ f''4 } >> r4 R2 R2 <g g'>4\f r <c' c''> r R2 R2 << { f''2~ f''2 g''4 } \\ { f''2\ff~ f''2 g''4 } >> <g' g''>4
 R2 r4 <g g'> r <c' c''> R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 }

 R2 R2 R2 r2^\fermata R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2 R2 R2 <g g'>4\pp r4 R2 << { c'4 } \\ { c'4 } >> r4 R2 << { c'4 } \\ { c'4 } >> r4 R2
 <g g'>4 r R2 <g g'>4 r R2 <c' c''>2\f~ <c' c''>2 <c' c''>4 r r8 <e' e''>8[ <e' e''> <e' e''>]
 <e' e''>2~ <e' e''>2 <e' e''>4 r
 \set crescendoText = \markup { \italic "piu f" } %\set crescendoSpanner = #'dashed-line
 r8 <g' g''>\cresc[ <g' g''> <g' g''>] <g' g''>4 r r4 <g' g''>8 <g' g''> <g' g''>4\! r4 << { d''4 } \\ { d''4 } >> r4
 R2 R2 r4 << { c'8 c' c'4 } \\ { c'8 c' c'4 } >> r4 R2 R2 r4 << { d''8 d'' } \\ { d''8 d'' } >> <g' d''>4 r R2 R2
 R2 R2 R2 R2 r4 <g g'>8 <g g'> <c' c''>4 r4 << { c'2 c'2 } \\ { c'2 c'2 } >> R2 R2 << { c'2 c'2 } \\ { c'2 c'2 } >>
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 r8 << { d''8[ d'' d''] d''2 d''2 d''2~ d''2 } \\ { d''8\ff[ d'' d''] d''2 d''2 d''2~ d''2 } >>
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 r8 <g' g''>8\ff[ <g' g''> <g' g''>]
 <g' g''>2^\fermata r8 <g' g''>[ <g' g''> <g' g''>]  <g' g''>2~ <g' g''>2^\fermata R2 R2 R2 R2
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 <c' c''>4\p r4

 \cadenzaOn 
<g g'>4\f %s4 s2 s2
 r4^\fermata %s2 s4 \cadenzaOff \bar "|"
s2*4    \cadenzaOff
s2
 R2 R2 R2 R2 R2 R2 R2 R2 R2 <c' c''>4\f r R2 <c' c''>4 r
 R2 R2 R2 R2 R2 R2 <c' c''>4\f r <c' c''>\f r R2 R2 r4 <c' c''>8[ <c' c''>] <g g'>4 r
 R2 R2 r4 <c' c''>8[ <c' c''>] <c' c''>2\ff~ <c' c''>~ <c' c''>~ <c' c''> <c' c''>4 r R2 <g g'>4 r R2 R2 R2
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2 R2 R2 R2 R2 R2 <g' d''>2\ff~ <g' d''>4 <g' d''> <e' c''>4 r <g g'> r <c' c''> r
 <c' c''>4 r <c' c''> r <g g'> r <g' d''>2~ <g' d''>2 <c'' e''>4 <c' c''> r <g g'> r <c' c''> r <c' c''> r <c'' e''> r <g' d''>
 <e' c''>4 r4 R2 R2 r8 <g g'>8[ <g g'> <g g'>] <c' c''>4 r R2 R2 r8 <g g'>[ <g g'> <g g'>] <c' c''>4 r
 r8 <g g'>[ <g g'> <g g'>] <c' c''>4 r r8 <g g'>[ <g g'> <g g'>] <c' c''>2:8
 <c' c''>2~ <c' c''>2:8 <c' c''>2~ <c' c''>2:8 <c' c''>2~ <c' c''>2:8 <c' c''>2 R2 R2 R2 R2 R2 R2
 R2 R2 r8 <c' c''>8\ff[ <c' c''> <c' c''>] <c' c''>2~ <c' c''>~ <c' c''>~ <c' c''> <c' c''>4 r4
 r8 <c' c''>8[ <c' c''> <c' c''>] <c' c''>4 r4 R2 <g g'>4 r4 R2 R2 R2 <g g'>4 r4
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 r4 <g g'> <g g'> <g g'> <g g'> <g g'> <g g'> <c' c''> <c' c''> <c' c''>
 <c' c''>4 <g g'> <g g'> <g g'> <g g'> <g g'> <c' c''>2~ <c' c''> <c' c''>~ <c' c''> <c' c''>~ <c' c''> <c' c''>~ <c' c''>
 <g g'>2 <g g'> <c' c''>4\staccato r <c' c''>\staccato r <c' c''>\staccato r <c' c''>\staccato r
 <g g'>4\staccato r <g g'>\staccato r <c' c''>2
 <c' c''>4 <c' c''> <c' c''>2 <c' c''>4 <c' c''> <c' c''>2 <c' c''>4 <c' c''> <c' c''>2
 <g g'>4 <g g'> <g g'>2 <g g'>4 <g g'> <g g'>2 <g g'>4 <g g'> <g g'>2 <g g'>4 <g g'> <c' g'>4 r4 R2 R2
 <c' c''>4 <c' c''> R2 <c' c''>4 <c' c''> r4 <g g'> r <g g'> R2 R2
 <c' c''>4 <c' c''> <c' c''> <c' c''> <c' c''> <c' c''> <c' c''> <c' c''> r4 <g g'> r <g g'> <c' c''> r
 R2 R2 R2 R2 r8 <g g'>8[ <g g'> <g g'>] <c' c''>4 r4
 R2 R2 r8 <g g'>[ <g g'> <g g'>] <g g'>2\ff^\fermata r8 <g g'>[ <g g'> <g g'>] <g g'>2~ <g g'>2^\fermata
 R2 R2 R2 R2 R2 R2 R2 R2 r8 <g g'>\ff[ <g g'> <g g'>] <c' c''>4 r r8 <g g'>[ <g g'> <g g'>] <c' c''>4 r
 r8 <g g'>[ <g g'> <g g'>] <c' c''>4 <g g'> <c' c''> <g g'> <c' c''> <g g'> <c' c''> <g g'>
 <c' c''>4 r <g g'> r << { c'4 } \\ { c'4 } >> r4 \bar "|."
}



 timpani = {
 \set Staff.instrumentName = "Timpani in C.G."
 \set Staff.midiInstrument = "timpani"
 \clef bass
 \key c \major
 \time 2/4
 \repeat volta 2 {
 R2 r2^\fermata R2 R2 r2^\fermata R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 r8 g,8_\markup { \dynamic p \italic "cresc." }[ g, g,] c4\f r c r g, r4^\fermata R2 R2 r2^\fermata
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2 R2 c4\f r c\f r R2 R2 r4 c8 c g,4 r R2 R2 r4 c8 c c2:8\ff c2:8 c2:8 c2:8 c4 r R2 R2
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 g,4\f r c4 r R2 R2 R2 R2 r4 g,4
 R2 r4 g, r c R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 }

 R2 R2 R2 r2^\fermata R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2 R2 R2 g,4\pp r4 R2 c4 r R2 c4 r R2 g,4 r R2 g,4 r R2 c2:8\f c2:8 c4 r r8 g,[ g, g,] g,2:8 g,2:8 g,4 r
 \set crescendoText = \markup { \italic "piu f" } %\set crescendoSpanner = #'dashed-line
 r8 g,8\cresc[ g, g,] g,4 r r4 g,8 g, g,4\! r4 R2 R2 R2 R2 R2 R2 R2 R2 g,4 r R2 R2
 R2 R2 R2 R2 r4 g,8 g, c4 r4 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 r8 g,8\ff[ g, g,] g,2^\trill_\markup { \italic "ten." }
 r8 g,8[ g, g,] g,2~ \startTrillSpan g,2^\fermata_\markup { \italic "ten." } \stopTrillSpan R2 R2 R2 R2
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 c4\p r4

 \cadenzaOn
 g,4\f %s4 s2 s2
 r4^\fermata %s2 s4 \cadenzaOff \bar "|"
s2*4    \cadenzaOff
s2

 R2 R2 R2 R2 R2 R2 R2 R2 R2 c4\f r R2 c4 r R2 R2 R2 R2 R2 R2 c4\f r c4\f r R2 R2 r4 c8[ c] g,4 r
 R2 R2 r4 c8[ c] c2:8\f c2:8 c2:8 c2:8 c4 r R2 g,4 r R2 R2 R2
 R2 R2 R2 R2 R2 R2 R2 r8 g,8\p[ g, g,] c4 r4 R2 R2 R2 R2 R2 R2 r8 g,8[ g, g,] c4 r4
 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2
 R2 R2 R2 R2 R2 R2 R2 R2 g,2\ff~ \startTrillSpan g,4 g,4 \stopTrillSpan c4 r g, r c r
 c4 r g, r g, r g,2~ \startTrillSpan g,2 c4 \stopTrillSpan c4 r4 g, r c r c r g, r g,
 c4 r4 R2 R2 r8 g,8[ g, g,] c4 r4 R2 R2 r8 g,8[ g, g,] c4 r4 r8 g,[ g, g,] c4 r r8 g,[ g, g,]
 c2:8 c4 r r8 c[ c c] c4 r r8 c[ c c] c4 r r8 c[ c c] c4 r R2 R2 R2 R2 R2 R2
 R2 R2 r8 c8\ff[ c c] c2:8 c2:8 c2:8 c2:8 c4 r4 r8 c8[ c c] c4 r4 R2 g,4 r4 R2 R2
 R2 g,4 r4 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 R2 r4 g,4 g, g, g, g, g, c c c c g, g, g, g, g,
 c2:8 c4 r c2:8 c4 r c2:8 c4 r c2:8 c4 r g,2:8 g,4 r c4\staccato r c\staccato r c\staccato r c\staccato r
 g,4\staccato r g,\staccato r c\staccato r c c c r c c c r c c c r
 g,4 g, g, r R2 R2 g,4 g, g, r R2 R2 R2 R2 c4 c R2 c4 c r4 g, r g, R2 R2
 c4 c c c c c c c r4 g, r g, c4 r R2 R2 R2 R2 r8 g,[ g, g,] c4 r4
 R2 R2 r8 g,8[ g, g,] g,2\ff^\trill^\fermata r8 g,[ g, g,] \startTrillSpan g,2~ g,2^\fermata \stopTrillSpan
 R2 R2 R2 R2 R2 R2 R2 R2 r8 g,8\ff[ g, g,] c4 r r8 g,[ g, g,] c4 r r8 g,[ g, g,]
 c4 g, c g, c g, c g, c r g, r c r \bar "|."
}



violinoone = {
% \set Staff.instrumentName = "Violino I."
 \set Staff.midiInstrument = "violin"
 \override MultiMeasureRest #'expand-limit = 1
 \compressFullBarRests
 \clef treble
 \key c \minor
 \time 2/4
 \repeat volta 2 {
 r8 g'\ff[ g' g'] ees'2^\fermata r8 f'[ f' f'] d'2~ d'2^\fermata R2*2 r8 ees''8\p[ ees'' ees''] c''2~ c''4 r4 R2
 r8 f''8[ f'' f''] d''2~ d''8[ g'' g'' f''] ees''2( d''8)[ g'' g'' f''] ees''2( d''8_\markup { \italic "cresc." })[ g'' g'' f'']
 ees''4\f r <a fis' c''> r << { g''2^\fermata } \\ { <g d' b'>4 s4 } >>
 r8 aes'8\ff[ aes' aes'] f'2~ f'2^\fermata
 r8 aes'8\p[ aes' aes'] f'2~ f'2~ f'2 ees'8[ aes' aes' aes'] f'2~ f'2~ f'2 ees'8[ g' c'' c'']
  c''2\cresc b'8[ b' b' d''] d''2 c''8[ c'' c'' ees''] ees''8\!\sf[( d'') d''\staccato f''\staccato]
 f''8\sf[( e'') e''\staccato g''\staccato] g''\sf[( f'') f''\staccato aes''\staccato] aes''\sf[( g'') g''\staccato bes''\staccato]
 bes''\sf[( aes'') aes''\staccato c'''\staccato] c'''\sf[( b'') b''\staccato d'''\staccato] c'''\f[ ees''' ees''' ees''']
 c'''8 g''[ g'' g''] ees'' c''[ g' g'] ees'[ c' c' c'] b f'''[ d''' d'''] b''[ g'' f'' f''] d''[ b' g' f'] d'[ b c' c']
 c'8\ff ees'''[ ees''' ees'''] c''' a''[ a'' a''] ges'' ees''[ ees'' ees''] c'' <a a'>[ <a a'> <a a'>]
 <a a'>4 r R2 <bes f' bes'>4 r
 R2*4 bes'4\p( ees''_\markup { \italic "dolce" } d'' ees'' f'' c'') c''( bes') R2*4 bes'4\p( ees'' d'' ees'' f'' c'') c''( bes') bes'( c'' des'' c'') bes'( c'' bes' aes') des''( ees'' f'' ees'')
 des''( ees'' des'' c'') ees''( f''  ges''\cresc f'' ees'' f'') ges''( f'' ees'' f'') ges''( f'' ees'' f'')
 ges''( f'' ees'' f'' ges'' f'' ges'' a''\!)
 <bes' bes''>2\ff~ <bes' bes''>8[ c'''\staccato bes''\staccato aes''!\staccato] aes''[( g'') f''\staccato ees''\staccato]
 ees''[( d'') c''\staccato d''\staccato] f''[( ees'') bes'\staccato g'\staccato] d''[( c'') aes'\staccato f'\staccato]
 c''[( bes') g'\staccato ees'\staccato] bes8 a''([ bes'' a''] bes''[ a'' bes'' a''])
 bes''\staccato[ c'''\staccato bes''\staccato aes''!\staccato] aes''[( g'') f''\staccato ees''\staccato]
 ees''[( d'') c''\staccato d''\staccato] f''[( ees''\staccato) bes'\staccato g'\staccato]
 d''[( c'') aes'\staccato f'\staccato] c''[( bes') g'\staccato ees'\staccato] bes[ bes' bes'' bes'']
 ees''2~ ees''2~ ees''2~ ees''8 f''8[ f'' f''] g''2~ g''2~ g''2~ g''8 <bes' bes''>8[ <bes' bes''> <bes' bes''>]
 <bes' bes''>4 r r8 <bes' bes''>[ <bes' bes''> <bes' bes''>] <bes' bes''>4 r
 r8 <f'' d'''>8[ <f'' d'''> <f'' d'''>] <g'' ees'''>4 r R2*2 }
\pageBreak

 R2 r8 des'8\ff[ des' des'] c'2~ c'2^\fermata
 R2*2 r8 aes''8\p[ aes'' aes''] f''2~ f''4 r4 R2 r8 bes''8[ bes'' bes''] g''2~ g''8[ c''' c''' bes'']
 aes''2( g''8)[ c''' c''' bes''] aes''2( g''8)[ c''' c''' bes'']
  aes''\<[ aes'' aes'' g''] f''[ f'' f'' ees''] d''[ d'' d'' c''\!] b'4\p r r8 ees''[ ees'' f'']
 g''2~ g''8[ ees'' ees'' f''] g''2~  g''2\<( a''4 bes'' c''' cis''')
 <d'' d'''>2\!\p~ <d'' d'''>2~ <d'' d'''>2~ <d'' d'''>2~ <d'' d'''>2~ <d'' d'''>8[ g'' g'' a''] bes''4 r r8 fis''8[ a'' bes'']
 c'''4 r4 r8 fis''8[ a'' bes''] c'''4 r4 r8 g''8[ bes'' c'''] d'''4 r
 r8 g''8_\markup { \italic "cresc." }[ bes'' c'''] d'''[ bes'' c''' d'''] <ees'' ees'''>2:8\f <ees'' ees'''>2:8
 <ees'' ees'''>4 r r8 <e'' e'''>8[ <e'' e'''> <e'' e'''>] <e'' e'''>2:8 <e'' e'''>2:8 <e'' e'''>4 r
 \set crescendoText = \markup { \italic più \dynamic f } %\set crescendoSpanner = #'dashed-line
 r8 <d'' d'''>\cresc[ <d'' d'''> <d'' d'''>] <d'' d'''>4 r r4 cis'''8 cis''' cis'''4 d'''8 d''' d'''8\! d'''8\ff[ d''' d''']
 g''2\sf a''\sf d''2\sf~ d''2~ d''2~ d''4 fis''8 fis'' a''4 d'''8 d''' b''8 g''8[ g'' g''] c''2\sf d''2\sf
 g'2\sf~ g'2~ g'2~ g'4 b'8 b' d''4 g''8 g'' e''4 r4 R2*2 <g e'>2 <aes f'> R2*2 <g e'>2 <aes f'> R2*2 ges'2 a'2 R2*2 bes'2_\markup { \italic "dimin." } R2 ces''2 R2 des''2 R2 cis'2\p R2 cis'2_\markup { \italic "sempre più"  \dynamic p } R2
 cis'2 R2 d'!2\pp R2 d'2 R2 d'2 R2 d'8\ff d''[ d'' d''] b'2 c'' a'2~ a'2 R2 d'2\pp R2 d'2 R2 d'2 R2
 d'4\f r4 r8 aes''\ff[ aes'' aes''] f''2~ f''8 aes''[ aes'' aes''] f''2~ f''8 aes''[ aes'' aes'']
 f''8 aes''[ aes'' aes''] f''[ aes'' aes'' aes''] f'' g''[ g'' g''] ees''2^\fermata r8 f''[ f'' f''] d''2~ d''2^\fermata
 R2 r8 aes'\p[ aes' aes'] g'8 ees''[ ees'' ees''] c''4 r4
 R2 r8 aes'[ aes' aes'] g' f''[ f'' f''] d''2~ d''8[ g'' g'' f''] ees''2 d''8[ g'' g'' f''] ees''2 d''8[ g'' g'' f'']
 ees''4_\markup { \italic "cresc." } r4 <aes fis' c''>4 r4

 \cadenzaOn 
<g d' b' g''>4\ff % s4 s2 s2
 r4^\fermata% s2 s4 \cadenzaOff \bar "|"
s2*4    \cadenzaOff
s2

 r8 aes'\p[ aes' aes'] f'2~~ f'2~ f'2 ees'8 aes'8_\markup { \italic "cresc." }[ aes' aes'] f' d'[ d' d']
 b8 aes[ aes aes] g b'[ b' b'] c''8\f[ g' c'' c''] c''2 b'8[ b' b' d''] d''2
 c''8[ c'' c'' ees''] ees''\sf[( d'') d''\staccato f''\staccato] f''\sf[( e'') e''\staccato g''\staccato]
 g''\sf[( f'') f''\staccato aes''\staccato] aes''\sf[( g'') g''\staccato bes''\staccato]
 bes''\sf[( aes'') aes''\staccato c'''\staccato] c'''\sf[( b'') b''\staccato d'''\staccato] c'''8\f ees'''[ ees''' ees''']
 c'''8 g''[ g'' g''] ees''[ c'' g' g'] ees'[ c' c' c'] b f'''[ d''' d'''] b''[ g'' f'' f''] d''[ b' g' f'] d'[ b c' c']
 c'8\ff ees'''[ ees''' ees'''] c''' a''[ a'' a''] fis'' ees''[ ees'' ees''] c'' a'[ a' a'] fis'4 r R2 <g g'>4 r R2*4 g'4\p( c'' b' c'' d'' a') a'( g') R2*4 g'4( c'' b' c'' d'' a') a'( g') R2*4 bes'!4( c'' des'' c'') R2*2 c''4( d''! ees'' d'') R2*2 f''4( g''  aes''!\cresc g'' f'' g'') aes''( g'' f'' g'')
 aes''4( g'' f'' g'') aes''( g'' fis'' g'') a''( g'' fis'' g'') a''( g'' fis'' g'' fis'' g'' fis'' g''\!)
 g''2\ff~ g''8[ a''\staccato g''\staccato f''\staccato] f''[( e'') d''\staccato c''\staccato] c''[( b') a'\staccato b'\staccato]
 d''[( c'') g'\staccato e'\staccato] b'[( a') f'\staccato d'\staccato] a'[( g') e'\staccato c'\staccato]
 g8\staccato fis''([ g'' fis''] g''[ fis'' g'' fis'']) g''\staccato[ a''\staccato g''\staccato f''!\staccato]
 f''[( e'') d''\staccato c''\staccato] c''[( b') a'\staccato b'\staccato] d''[( c'') g'\staccato e'\staccato]
 b'[( a') f'\staccato d'\staccato] a'[( g') e'\staccato c'\staccato] g[ g' g'' g'']
 c''2~ c''2~ c''2~ c''8 d''[ d'' d''] e''2~ e''~ e''~ e''8 g''[ g'' g''] g''4 r r8 g''[ g'' g''] g''4 r
 r8 <d'' b''>[ <d'' b''> <d'' b''>] c'''2\sf~ c'''2:8 c'''2\sf~ c'''2:8 c'''2\sf~ c'''2:8 c'''2\sf~ c'''2:8
 des'''2:8\ff des''' des''' des''' des'''4 r R2*3 r8 <ees'' ees'''>8\ff[ <ees'' ees'''> <ees'' ees'''>]
 <ees'' ees'''>2:8 <ees'' ees'''>2:8 <ees'' ees'''>2:8 <ees'' ees'''>2:8 <ees'' ees'''>4 r4 R2*4 b'8([ c'' d'' ees''] f''[ g'' aes'' g''] aes''[ g'' aes'' g'']) R2 b'8([ c'' d'' ees''] f''[ g'' aes'' g''] aes''[ g'' aes'' g''])
 aes''8[ g'' bes'' aes''] g''[ f'' aes'' g''] f''[ ees'' g'' f''] ees''[ d'' f'' ees''] d''[ c'' ees'' d''] c''[ bes' d'' c'']
 bes'[ aes' c'' bes'] aes'[ g' bes' aes'] f'[ g' ees' g'] d'[ g' ees' g'] f'[ g' ees' g'] f'[ g' g' c''] aes'[ c'' g' c'']
 aes'[ c'' b' f''] c''[ f'' b' f''] c''[ f'' d'' g''] ees''4\sf( c'') d''\staccato ees''\staccato
 f''4\sf( d'') ees''\staccato f''\staccato g''( ees'') f''\staccato g''\staccato aes''( f'') g''\staccato a''\staccato
 b''4( g'') a''\staccato b''\staccato c'''( g'') aes''!\staccato ees''\staccato f''\staccato d''\staccato
 ees''4\staccato f''\staccato g''\staccato fis''\staccato g''\staccato g'\staccato c''\staccato r R2*2 ees'4\staccato f'\staccato g'( ees') R2*2 b'4\staccato c''\staccato d''( b') R2*2 b'4\staccato c''\staccato d''( b') R2*4 aes'4\sf( g') R2 aes''4( g'') <g ees' c'' g''>4 r <g d' b' g''> r ees''4( d'' c'' bes' aes' g') R2
 aes'4( g') aes''( g'') <g ees' c'' g''>4 r <g d' b' g''> r <g ees' c''>8 g''[ g'' g'']
 g''2~ g''2~ g''2~ g''2~ g''2:8 c''8 g''[ g'' g'']
 g''2:8 g''2:8 g''2:8 ees''2\ff^\fermata r8 f''8[ f'' f''] d''2~ d''2^\fermata R2
 r8 aes'8\pp[ aes' aes'] g' ees''[ ees'' ees''] c''2~ c''4 r r8 aes'[ aes' aes'] g' ees''[ ees'' ees'']
 c''2~ c''8 <b' g''>8\ff[ <b' g''> <b' g''>] <c'' g''>4 r r8 <b' g''>[ <b' g''> <b' g''>] <c'' g''>4 r
 r8 <b' g''>[ <b' g''> <b' g''>] <c'' g''>4 <d' b' g''> <ees' c'' g''> <d' b' g''>
 <ees' c'' g''>4 <g' d'' b''> <g' ees'' c'''> <g' d'' b''> <g' ees'' c'''> r <g d' b'> r <g ees' c''> r \bar "|."
}




violinotwo = {
% \set Staff.instrumentName = "Violino II."
 \set Staff.midiInstrument = "violin"
 \override MultiMeasureRest #'expand-limit = 1
 \compressFullBarRests
 \clef treble
 \key c \minor
 \time 2/4
  \repeat volta 2 {
 r8 g'\ff[ g' g'] ees'2^\fermata r8 f'[ f' f'] d'2~ d'2^\fermata r8 g'8\p[ g' g'] ees'2~ ees'2~ ees'2~ ees'8[ g' g' g']
 d'2~ d'2 g'2~ g'2~ g'8[ ees' ees' f'] g'2~ g'8[ ees' ees' f'] g'8_\markup { \italic "cresc." }[ d'' d'' g']
 <c' g' ees''>4\f r <a fis' c''> r <g d' b'>4 r4^\fermata
 r8 aes'8\ff[ aes' aes'] f'2~ f'2^\fermata R2 r8 d'8\p[ d' d'] b2~ b2 c'4 r r8 d'8[ d' d'] b2~ b2 c'8[ g' g' ees']
  f'2\cresc~ f'8[ aes' aes' f'] g'2~ g'8[ g' g' ees'] aes'8\!\sf[ aes' aes' f']
 bes'8\sf[ bes' bes' g'] c''\sf[ c' c' aes] e'\sf[ e' e' bes] f'\sf[ f' f' c'] aes'\sf[ aes' aes' f']
 g'8\f <ees' c''>[ <ees' c''> <ees' c''>] <ees' c''>2:8 <ees' c''>2:8 <ees' c''>2:8
 <d' b'>8 f''[ d'' d''] b'[ g' f' f'] d'[ b g f'] d'[ b c' c'] c''8\ff ees''[ ees'' ees''] c'' a'[ a' a'] ges' ees'[ ees' ees']
 c'8 <a a'>[ <a a'> <a a'>] <a a'>4 r R2 <bes f' bes'>4 r
 R2*4 g'2\p( aes') aes'( g') g'( aes') aes'( g') g'( aes') aes'( g') g'~ g' g'( f') aes'( bes') bes'( aes')
 ees'4( f'  ges'\cresc f' ees' f') ges'( f' ees' f') ges'( f' ees' f') ges'( f' ees' f' ges' f' ges' a'\!)
 <bes' bes''>2\ff~ <bes' bes''>8[ c'''\staccato bes''\staccato aes''!\staccato] aes''[( g'') f''\staccato ees''\staccato]
 ees''[( d'') c''\staccato d''\staccato] f''[( ees'') bes'\staccato g'\staccato] d''[( c'') aes'\staccato f'\staccato]
 c''[( bes') g'\staccato ees'\staccato] bes8 a'([ bes' a'] bes'[ a' bes' a'])
 bes'\staccato[ c'''\staccato bes''\staccato aes''!\staccato] aes''[( g'') f''\staccato ees''\staccato]
 ees''[( d'') c''\staccato d''\staccato] f''[( ees''\staccato) bes'\staccato g'\staccato]
 d''[( c'') aes'\staccato f'\staccato] c''[( bes') g'\staccato ees'\staccato] bes[ bes' bes'' bes'']
 ees'2~ ees'2~ ees'2~ ees'8 d'8[ d' d'] ees'2~ ees'2~ ees'2~ ees'8 <f' d''>8[ <f' d''> <f' d''>]
 <g' ees''>4 r r8 <f' d''>[ <f' d''> <f' d''>] <g' ees''>4 r
 r8 <bes' f''>8[ <bes' f''> <bes' f''>] <ees' bes' g''>4 r R2*2 }

 R2 r8 des'8\ff[ des' des'] c'2~ c'2^\fermata
 r8 c''8\p[ c'' c''] aes'2~ aes'2~ aes'2~ aes'8 c''[ c'' c''] g'2~ g'2~ g'2~ g'2
 aes'8[ aes' aes' bes'] c''2~ c''8[ aes' aes' bes'] c''2~ c''4 r4 R2*3 r8 ees'8\p[ ees' f']
 g'2~ g'8[ ees' ees' f'] g'2~  g'2\<( a'4 bes' c'' cis'') d''2\!\p~ d''8[ g' g' a'] fis'4 r
 r8 g''8[ g'' a''] fis''4 d''4~ d''8[ g' g' a'] bes'4 r r8 fis'[ a' bes'] c''4 r r8 fis'8[ a' bes'] c''4 r
 r8 g'8[ bes' c''] d''4 r r8 g'8_\markup { \italic "cresc." }[ bes' c''] d''[ bes' c'' d'']
 a'8\f[ <a' fis''> <a' fis''> <a' fis''>] <a' fis''>2:8 <a' fis''>4 r4 r8 <g' bes'>8[ <g' bes'> <g' bes'>]
 <g' bes'>8 <bes' g''>[ <bes' g''> <bes' g''>] <bes' g''>2:8 <bes' g''>4 r4
 \set crescendoText = \markup { \italic "piu f" } %\set crescendoSpanner = #'dashed-line
 r8 <bes' g''>\cresc[ <bes' g''> <bes' g''>] <bes' g''>4 r r4 cis''8 cis'' cis''4 d''8 d'' d''8\! d''8\ff[ d'' d'']
 g'2\sf a'\sf d'2\sf~ d'2~ d'2~ d'4 fis'8 fis' a'4 d''8 d'' b'8 g'8[ g' g'] c'2\sf d'2\sf
 g2\sf~ g2~ g2~ g4 b8 b d'4 g'8 g' e'4 r4 R2*2 bes2 c' R2*2 bes2 c' R2*2 des'2 a2 R2*2 f'2_\markup { \italic "dimin." } R2 ces'2 R2 aes!2 R2 a2\p R2 a2_\markup { \italic "sempre più"  \dynamic p } R2
 a2 R2 a2\pp R2 a2 R2 a2 R2 a8\ff d'[ d' d'] b2 c'2 a2~ a2 R2 aes!2\pp R2 aes2 R2 aes2 R2
 aes4\f r4 r8 aes'8\ff[ aes' aes'] f'2~ f'8 aes'[ aes' aes'] f'2~ f'8 aes'[ aes' aes'] f' aes'[ aes' aes']
 f'8[ aes' aes' aes'] f' g'[ g' g'] ees'2^\fermata r8 f'8[ f' f'] d'2~ d'2^\fermata
 r8 g'8\p[ g' g'] ees'2_\markup { \italic "pizz." }~ ees'2~ ees'4 r4
 r8 g'8[ g' g'] d'2~ d'2~ d'4 r4 R2 r8 ees'8[ ees' f'] g'2~ g'8[ ees' ees' f'] g'[ b c' d']
 ees'4_\markup { \italic "cresc." } r4 <aes fis' c''>4 r4

 \cadenzaOn 
<g d' b' g''>4\ff %s4 s2 s2
 r4^\fermata %s2 s4 \cadenzaOff \bar "|"
s2*4    \cadenzaOff
s2

 R2 r8 d'8\p[ d' d'] b2~ b2 c'8 aes'_\markup { \italic "cresc." }[ aes' aes'] f' d'[ d' d'] b aes[ aes aes]
 g8 d'[ d' d'] ees'\f[ ees' g' g'] f'2~ f'8[ aes' aes' f'] g'2~ g'8[ g' g' ees'] aes'\sf[ aes' aes' f'] bes'\sf[ bes' bes' g']
 c''\sf[ c' c' aes] e'\sf[ e' e' bes] f'\sf[ f' f' c'] aes'\sf[ aes' aes' f'] g'8\f <ees' c''>[ <ees' c''> <ees' c''>]
 <ees' c''>2:8 <ees' c''>2:8 <ees' c''>2:8 <d' b'>8 f''[ d'' d''] b'[ g' f' f'] d'[ b g f'] d'[ b c' c']
 c''8\ff ees'''[ ees''' ees'''] c''' a''[ a'' a''] fis'' ees''[ ees'' ees''] c'' a'[ a' a'] a4 r R2 <g g'>4 r R2*4 e'2\p( f'2) f'2( e'2) R2*4 e'2( f') f'( e') R2*4 
%\pageBreak
bes'2( g') g'( f') a'~ a' a'( g')
 f'4( g'  aes'!\cresc g' f' g') aes'( g' f' g') aes'4( g' f' g')
 aes'4( g' fis' g') a'( g' fis' g') a'( g' fis' g' fis' g' fis' g'\!)
 g''2\ff~ g''8[ a''\staccato g''\staccato f''\staccato] f''[( e'') d''\staccato c''\staccato] c''[( b') a'\staccato b'\staccato]
 d''[( c'') g'\staccato e'\staccato] b'[( a') f'\staccato d'\staccato] g[ g c' c']
 b8\staccato fis'([ g' fis'] g'[ fis' g' fis']) g'\staccato a''\staccato[ g''\staccato f''!\staccato]
 f''[( e'') d''\staccato c''\staccato] c''[( b') a'\staccato b'\staccato] d''[( c'') g'\staccato e'\staccato]
 b'[( a') f'\staccato d'\staccato] a'[( g') e'\staccato c'\staccato] g[ g' g'' g'']
 e'2~ e'~ e'~ e'8 b[ b b] c'2~ c'~ c'~ c'8 <d' b'>[ <d' b'> <d' b'>] <e' c''>4 r r8 <d' b'>[ <d' b'> <d' b'>] <e' c''>4 r
 r8 <b' g''>[ <b' g''> <b' g''>] e''2\sf~ e''2:8 <c'' f''>2\sf~ <c'' f''>2:8 <c'' g''>2\sf~ <c'' g''>2:8
 <c'' aes''!>2\sf~ <c'' aes''>2:8 des''2\ff des'' des'' des'' des''4 r4 R2*3 r8 <ees'' c'''>8\ff[ <ees'' c'''> <ees'' c'''>] <ees'' c'''>2:8 <ees'' c'''>2:8 <ees'' c'''>2:8 <ees'' c'''>2:8
 <ees'' c'''>4 r4 R2*4 b'8([ c'' d'' ees''] f''[ g'' aes'' g''] aes''[ g'' aes'' g'']) R2
 b'8([ c'' d'' ees''] f''[ g'' aes'' g''] aes''[ g'' aes'' g'']) aes''8[ g'' bes'' aes''] g''[ f'' aes'' g''] f''[ ees'' g'' f'']
 ees''[ d'' f'' ees''] d''[ c'' ees'' d''] c''[ bes' d'' c''] bes'[ aes' c'' bes'] aes'[ g' bes' aes']
 f'8[ g' ees' g'] d'[ g' ees' g'] f'[ g' ees' g'] f'[ g' g' c''] aes'[ c'' g' c'']
 aes'[ c'' b' f''] c''[ f'' b' f''] c''[ f'' d'' g''] ees''4\sf( c'') d''\staccato ees''\staccato
 f''4\sf( d'') ees''\staccato f''\staccato g''( ees'') f''\staccato g''\staccato aes''( f'') g''\staccato a''\staccato
 b''4( g'') a''\staccato b''\staccato c'''( g'') aes''!\staccato ees''\staccato f''\staccato d''\staccato
 ees''4\staccato f''\staccato g''\staccato fis''\staccato g''\staccato g'\staccato c''\staccato r R2*2 ees'4\staccato f'\staccato g'( ees') R2*2 b4\staccato c'\staccato d'( b) R2*2 b4\staccato c'\staccato d'( b) R2*4 f'4\sf( ees') R2 f'4( ees') <g ees' c'' g''>4 r <g d' b' g''> r ees'4( bes' c' g' aes ees') R2
 f'4( ees') f''( ees'') <g ees' c'' g''>4 r <g d' b' g''> r <g ees' c''>8 g'[ g' g'] g'2~ g'2~ g'2~ g'2~ g'2:8 c'8 g'[ g' g']
 g'2:8 g'2:8 g'2:8 ees'2\ff^\fermata r8 f'8[ f' f'] d'2~ d'2^\fermata r8 g'\pp[ g' g']
 ees'2~ ees'2~ ees'2~ ees'8 g'[ g' g'] ees'2~ ees'2~ ees'2~ ees'8 <d' b'>\ff[ <d' b'> <d' b'>]
 <ees' c''>4 r r8 <d' b'>[ <d' b'> <d' b'>] <ees' c''>4 r r8 <d' b'>[ <d' b'> <d' b'>]
 <ees' c''>4 <g d' b'> <g ees' c''> <g d' b'> <g ees' c''> <d' b' g''> <ees' c'' g''> <d' b' g''>
 <ees' c'' g''>4 r <g d' b'> r <g ees' c''> r \bar "|."
}





pizz = \markup{\italic "pizz."} 
arco = \markup{\italic "arco"} 
crescendo = \markup{\italic "cresc."} 



viola = {
 %\set Staff.instrumentName = "Viola."
 \set Staff.midiInstrument = "viola"
 \override MultiMeasureRest #'expand-limit = 1
 \compressFullBarRests
 \clef alto
 \key c \minor
 \time 2/4
 \repeat volta 2 {
 r8 g8\ff[ g g] ees2^\fermata r8 f[ f f] d2~ d2^\fermata R2 r8 aes'8\p[ aes' aes'] g'2~ g'2~ g'4 r
 r8 aes'[ aes' aes'] g'2 d'2~ d'2 ees'8[ ees' ees' f'] g'2~ g'8[ ees' ees' f']
 g'4._\markup { \italic "cresc." } d'8 ees'4\f r aes r g r4^\fermata
 r8 aes8\ff[ aes aes] f2~ f2^\fermata R2 R2 r8 aes8\p[ aes aes] g2~ g4 r R2 r8 aes8\p[ aes aes] g2~ g8[ ees' ees' c']
  d'2\cresc~ d'8[ f' f' d'] ees'2~ ees'8[ ees' ees' c'] f'8\!\sf[ f' f' b]
 g'8\sf[ g' g' bes!] aes'\sf aes[ aes f] bes\sf[ bes bes g] c'\sf[ c' c' aes] f'\sf[ f' f' d']
 ees'8\f <c ees>[ <c ees> <c ees>] <c ees>2:8 <c ees>2:8 <c ees>2:8 <d f>2:8 <d f>2:8 <d f>2:8
 <d f>8[ <d f> <c ees> <c ees>] <c ees>8\ff <ees ges>[ <ees ges> <ees ges>]
 <ees ges>2:8 <ees ges>2:8 <ees ges>2:8 <ees ges>4 r R2 f4 r
 R2*4 ees'2\p( f') d'( ees') ees'( f') d'( ees') ees'( f') d'( ees') ees'( e') e'( c') f'( g') g'( d') R2
 r8  a8\cresc[ a a] a4 r r8 bes[ bes bes] bes4 r r8 ces'8[ ces' ces'] ces'4 r
 r8 c'!8[ c' c'] c'4 r r8 c'[ c' c'] c'4 c'8[ c'\!]
 d'2\ff~ d'4 d ees r f r g r aes r bes r bes r f8\ff[ f bes bes] f[ f bes bes] g[ g bes bes] aes[ aes bes bes]
 f'[( ees') bes\staccato g\staccato] d'[( c') aes\staccato f\staccato] c'[( bes) g\staccato ees\staccato]
 d8[ <f d'> <aes f'> <f d'>]
 g2~ g2~ g2~ g8 bes8[ bes bes] bes2~ bes2~ bes2~ bes8 bes8[ bes bes]
 bes4 r r8 bes8[ bes bes] bes4 r r8 bes8[ bes bes] ees'4 r R2*2 }

 R2 r8 des8\ff[ des des] c2~ c2^\fermata
 R2 c'2\p~ c'2~ c'8 des'8[ des' des'] c'2~ c'2~ c'2~ c'8 des'8[ des' des'] c'2~ c'2~ c'2~ c'2~ c'2~ 
 c'2\<( d'4 ees' f' fis') g'8\!\p[ g' g' f'!] ees'2 d'8[ g' g' f'] ees'2 d'8[ g' g' f']
  ees'8\<[ ees' ees' d'] c'[ c' c' bes] a[ a a g] fis4\!\p r4 r8 bes[ bes c']
 d'2~ d'8[ bes bes c'] d'[ d' d' c'] bes[ bes bes a] g[ g g f] ees[ ees ees d] c[ c' c' bes] a[ a a g] fis[ fis fis ees]
 d[ d d c] bes[ d' d' c'] bes_\markup { \italic "cresc." }[ bes bes a] g[ f ees d] c8\f <c c'>[ <c c'> <c c'>]
 <c c'>2:8 <c c'>4 r r8 cis8[ cis cis] cis8 cis'[ cis' cis'] cis'2:8 cis'4 r
 %\set crescendoText = \markup { \italic "piu f" } %\set crescendoSpanner = #'dashed-line
 r8 d'8 [_\markup{\italic "più" } d' d'] d'4\f r r4 e'8 e' e'4 fis8 fis fis4 r4 R2*2 r4 c''4~ c''4 a'4\staccato fis'\staccato d'\staccato
 c'4\staccato a\staccato fis\staccato d\staccato g4 r R2*2
 r4 f''!4~ f'' d''\staccato b'\staccato g'\staccato f'\staccato d'\staccato b\staccato g\staccato c'4 r
 R2*2 <c c'>2 <c c'> R2*2 g2 aes R2*2 bes2 ees R2*2
 f2_\markup { \italic "dimin." } R2 ges2 R2 f2 R2 fis2\p R2 fis2_\markup { \italic "sempre più" \dynamic p } R2
 fis2 R2 d!2\pp R2 d2 R2 d2 R2 d8\ff <d d'>[ <d d'> <d d'>] <d d'>2 <d d'> <d d'>~ <d d'>
 R2 f2\pp R2 f2 R2 f2 R2 f4\f r4 r8 aes\ff[ aes aes] f2~ f8 aes[ aes aes] f2~ f8 aes[ aes aes]
 f8 aes[ aes aes] f[ aes aes aes] f[ g g g] ees2^\fermata r8 f[ f f] d2~ d2^\fermata
 R2 c'4\p^\pizz r4 R2 c'4 r4
 R2 b4 r R2 b4 r R2 c'4 r b r r8 ees8^\arco[ ees f] g[ g a b] c'4_\markup { \italic "cresc." } r4
 aes!4 r4

 \cadenzaOn 
g4\ff %s4 s2 s2 
r4^\fermata %s2 s4 \cadenzaOff \bar "|" 
s2*4    \cadenzaOff
s2

R2*2 r8 aes8\p[ aes aes] g2
 g8 aes8_\markup { \italic "cresc." }[ aes aes] f d[ d d] b aes[ aes aes] g2:8 g8\f[ c' ees' ees']
 d'2~ d'8[ f' f' d'] ees'2~ ees'8[ ees' ees' c'] f'\sf[ f' f' b] g'\sf[ g' g' bes!] aes'\sf[ aes aes f] bes\sf[ bes bes g]
 c'\sf[ c' c' aes] f'\sf[ f' f' d'] ees'8\f <c ees>[ <c ees> <c ees>] <c ees>2:8 <c ees>2:8 <c ees>2:8
 <d f>2:8 <d f>2:8 <d f>2:8 <d f>8[ <d f> <c ees> <c ees>] <ees a>8\ff ees''[ ees'' ees'']
 c''8 a'[ a' a'] fis' ees'[ ees' ees'] c' a[ a a] c'4 r R2 <b d'>4 r R2*3
 R2 c'2\p( d') b( c') R2*4 c'2( d') b( c') R2*4 g'2( e') e'( c') f'( fis') fis'( d') R2
 r8  aes8\cresc[ aes aes] aes4 r4 r8 a[ a a] a4 r R2 f4( g) aes( g fis g) a( g fis g) a( g fis g fis g fis g\!)
 <g f'>2\ff~ <g f'>4 d8[ d] e[ e g g] f[ f g g] e[ e g g] d[ d a a] e[ e g g] d4 r
 d8[ d g g] d[ d g g] e[ e g g] f[ f b b] d'[( c') g\staccato e\staccato] b[( a) f\staccato d\staccato]
 a8[( g) e\staccato c\staccato] <d b>[ <d b> <f d'> <f d'>]
 g2~ g~ g~ g8 g[ g g] g2~ g~ g~ g8 g'[ g' g'] g'4 r r8 g'[ g' g'] g'4 r r8 g[ g g]
 g'2\sf~ g'2:8 f'2\sf~ f'2:8 c'2\sf~ c'2:8 aes!2\sf~ aes2:8 aes8\ff aes'[ aes' aes'] aes'2:8 aes'2:8 aes'2:8 aes'4 r R2*3
 r8 a8\ff[ a a] a a'[ a' a'] a'2:8 a'2:8 a'2:8 a'4 r4 R2*2 r8 g'\f[ g' g'] ees'2 f' d'2~ d'8[ g' g' g']
 ees'2 f' d'2~ d'8[ g' g' g'] ees'4 f' d' ees' c' d' bes c' aes bes g aes f g ees f
 d4 c' b c' d' c' d' e' f' e' f' g' aes' g a b c'2 d'4\staccato ees'\staccato
 f'4\sf( d') ees'\staccato f'\staccato g'( ees') f'\staccato g'\staccato aes'( f') g'\staccato a'\staccato
 b'4( g') a'\staccato b'\staccato c''( g') aes'!\staccato ees'\staccato f'\staccato d'\staccato
 ees'4\staccato f'\staccato g'\staccato fis'\staccato g'\staccato g\staccato c'\staccato r R2*2
 ees4\staccato f\staccato g( ees) R2*2
 g4\staccato a\staccato b( g) R2*2 g4\staccato a\staccato b( g) R2*4 <f aes>4\sf( <ees g>) R2 f4( c')
 <g g'>4 r g r c'4( bes aes g f ees) R2 <f aes>4( <ees g>) f'4( c') <g g'>4 r <g g'> r
 <c c'>8 g[ g g] g2~ g2~ g2~ g2~ g8 g8[ g g] c'8 g[ g g]
 g2:8 g2:8 g2:8 ees2\ff^\fermata r8 f[ f f] d2~ d2^\fermata 
 R2*8
 r8 g8\ff[ g g] c'4 r r8 g[ g g] c'4 r r8 g[ g g] c'4 g c' g c' g' c'' g' c''4 r g r c r \bar "|."
}





pizz = \markup{\italic "pizz."} 
arco = \markup{\italic "arco"} 
crescendo = \markup{\italic "cresc."} 


violoncello = {
 %\set Staff.instrumentName = "Violoncello."
 \set Staff.midiInstrument = "cello"
 \override MultiMeasureRest #'expand-limit = 1
 \compressFullBarRests
 \clef bass
 \key c \minor
 \time 2/4
 \repeat volta 2 {
 r8
 g,8\ff[ g, g,] ees,2^\fermata r8 f,[ f, f,] d,2~ d,2^\fermata R2 c'2\p~ c'2~ c'2~ c'2 b2~ b2~ b2~ b2
 c'2 b c'2 b8_\markup { \italic "cresc." }[ b b b] c'4\f r aes, r g, r4^\fermata
 r8 aes,8\ff[ aes, aes,] f,2~ f,2^\fermata R2*3 r8 g,8\p[ g, g,] c4 r R2*2 r8 g,\p[ g, g,] c4 r
 r8  c8\cresc[ c c] c4 r r8 c8[ c c] c4\!\sf r c4\sf r4
 c4\sf r c\sf r c\sf r c\sf r c\sf r c2\f~ c2~ c2~ c8[ c c c] g,2~ g,2~ g,2~ g,8[ g, c c] c2:8\ff c2:8 c2:8 c2:8 c4 r R2 d4 r
 R2*6 
r8 bes,8\p[ bes, bes,] ees4 r R2*2 r8 bes,8[ bes, bes,] ees4 r R2*2 r8 bes,8[ bes, bes,] ees4 r
 R2*2 r8 c8[ c c] f4 r R2*2 r8 ees8[ ees ees] aes4 r \clef tenor ees'4( f' 
 ges'\cresc f' ees' f')
 ges'( f' ees' f') ges'( f' ees' f') ges'( f' ees' f' ges' f' ges' c'\!)
 \clef bass d'2\ff~ d'4 d ees4 r f r g r aes r bes r bes, r d4\ff f d f ees g f aes g bes aes c' bes bes, bes bes,
 ees2~ ees2~ ees2~ ees8 bes,8[ bes, bes,] ees2~ ees2~ ees2~ ees8 bes,8[ bes, bes,]
 ees4 r r8 bes,8[ bes, bes,] ees4 r r8 bes,8[ bes, bes,] ees4 r R2*2 }

 R2 r8 des8\ff[ des des] c2~ c2^\fermata
 R2 
%\clef tenor 
 c'2\p~ c'2~ c'8 des'8[ des' des'] c'2~ c'2~ c'2~ c'8 des'8[ des' des'] 

%c'2~ c'2~ c'2~ c'2~ c'2~ 

<<
  \context Voice = "foo" {
    \clef bass
     c'2~ c'2~ c'2~ c'2~ c'2~ c'2\< 
 d'4( ees' f' fis') 

\clef tenor g'8\!\p[ 
g' g' f'!]
  }
  \context Voice = "foo" {
    \set countPercentRepeats = ##t
    \override PercentRepeat #'transparent = ##t
    \override PercentRepeatCounter #'staff-padding = #3
    \repeat percent 6 { s2 }
  }
>>



 ees'2 d'8[ g' g' f'] ees'2 d'8[ g' g' f']
  ees'8\<[ ees' ees' d'] 
\clef bass
c'[ c' c' bes] a[ a a g] fis4\!\p r4
 \clef bass r8 bes8[ bes c'] d'2~ d'8[ bes bes c'] d'[ d' d' c'] bes[ bes bes a] g[ g g f] ees[ ees ees d]
 c8[ c' c' bes] a[ a a g] fis[ fis fis ees] d[ d d c] bes,[ d' d' c'] bes_\markup { \italic "cresc." }[ bes bes a]
 g[ f ees d] <c, c>2:8\f <c, c>2:8\f <c, c>4 r r8 cis8[ cis cis] cis2:8 cis2:8 cis4 r
% \set crescendoText = \markup { \italic "piu f" } %\set crescendoSpanner = #'dashed-line
 r8 d8[_\markup{\italic "più"} d d] 
 d4\f r r4 e8 e e4 fis8 fis fis4\! r4 R2*2 r4 c'4~ c'4 a4\staccato fis\staccato d\staccato
 c4\staccato a,\staccato fis,\staccato d,\staccato g,4 r R2*2
 r4 f'!4~ f'4 d'\staccato b\staccato g\staccato f\staccato d\staccato b,\staccato g,\staccato c4 r
 R2*2 g,2 aes, R2*2 g,2 aes, R2*2 bes,2 c R2*2
 des!2_\markup { \italic "dimin." } R2 ees2 R2 f2 R2 fis,2\p R2 fis,2_\markup { \italic "sempre più" \dynamic p } R2
 fis,2 R2 fis,2\pp R2 fis,2 R2
 fis,2 R2 fis,8\ff d[ d d] b,2 c2 a,2~ a,2 R2 b,2\pp R2 b,2 R2 b,2 R2 b,8\ff aes,[ aes, aes,] f,2~ f,8 aes,8[ aes, aes,]
 f,2~ f,8 aes,[ aes, aes,] f, aes,[ aes, aes,] f, aes,[ aes, aes,] f,[ aes, aes, aes,] f, g,[ g, g,]
 ees,2^\fermata r8 f,[ f, f,] d,2~ d,2^\fermata R2 c4\p^\pizz r4 R2 c4 r4
 R2 b,4 r R2 b,4 r R2 c4 r b, r c r g, r c4_\markup { \italic "cresc." } r aes, r

 \cadenzaOn 
 g,4\ff^\arco %s4 s2 s2 
 r4^\fermata %s2 s4 
 %\cadenzaOff 
  s2*4 \cadenzaOff
 s2
 %\bar "|" 
 R2*3 

 r8 g,8\p[ g, g,]
 c8 aes_\markup { \italic "cresc." }[ aes aes] f d[ d d] b, aes,[ aes, aes,] g, g[ g g] c2:8\f c2~ c2:8 c2~
 c2:8 c4\sf r c\sf r c\sf r c\sf r c\sf r c\sf r c2\f~ c2~ c2~ c2:8 g,2~ g,2~ g,2~ g,8[ g, c c]
 c8\ff ees'[ ees' ees'] c' a[ a a] fis ees[ ees ees] c a,[ a, a,] c4 r R2 b,4 r 
 R2*6 r8 g,8\p[ g, g,] c4 r4 
 R2*6 r8 g,8[ g, g,] c4 r4 
 R2*6
\pageBreak
 r8 c8[ c c] f4 r4 R2*2 r8 d8[ d d] g4 r4
 \clef tenor f'4( g'  aes'!\cresc g' f' g') aes'( g' f' g') aes'4( g' f' g') aes'( g' fis' g')
 a'( g' fis' g') a'( g' fis' g' fis' g' fis' g'\!) \clef bass d'2\ff~ d'4 b4 c'4 r d' r e' r f' r g' r g r
 b,4 d b, d c e d f e g f a g g, g g,
 c2~ c~ c~ c8 g,[ g, g,] c2~ c~ c~ c8 g,[ g, g,] c4 r r8 g,[ g, g,] c4 r r8 g,[ g, g,]
 c2\sf~ c2:8 aes,!2\sf~ aes,2:8 e2\sf~ e2:8 f2\sf~ f2:8 f,8\ff f[ f f] f2:8 f2:8 f2:8 f4 r
 R2*3 r8 fis,\ff[ fis, fis,] fis, fis[ fis fis] fis2:8 fis2:8 fis2:8 fis4 r R2*2
 \clef tenor r8 g'8\f[ g' g'] ees'2 f' d'2~ d'8[ g' g' g'] ees'2 f' d'2~ d'8[ g' g' g']
 \clef bass
 ees'4 f' d' ees' c' d' bes c' \clef bass aes bes g aes f g ees f
 d4 c b, c d c d e f e f g aes g a b c'2~ c' aes!~ aes ees~ ees f ees d f ees4\staccato r c\staccato r
 f4\staccato r d\staccato r g\staccato r g,\staccato r c\staccato r R2*2 ees4\staccato f\staccato g( ees) R2*2
 g,4\staccato a,\staccato b,( g,) R2*2 g,4\staccato a,\staccato b,( g,) R2*4  f4\sf( c) R2 f4( c)
 g4 r g, r c'4( g aes ees f c) R2 f4( c) f( c) g4 r g, r c4 r R2*4  r8 g,8[ g, g,] c8 g,[ g, g,]
 g,2:8 g,2:8 g,2:8 ees,2\ff^\fermata r8 f,[ f, f,] d,2~ d,2^\fermata R2

% <c, g,>2\pp~ <c, g,>~ <c, g,>~ <c, g,>~ <c, g,>~ <c, g,>~ <c, g,>~ 


<<
  \context Voice = "foo" {
    \clef bass
      <c, g,>2\pp~ <c, g,>~ <c, g,>~ <c, g,>~ <c, g,>~ <c, g,>~ <c, g,>~ 
  }
  \context Voice = "foo" {
    \set countPercentRepeats = ##t
    \override PercentRepeat #'transparent = ##t
    \override PercentRepeatCounter #'staff-padding = #1
    \repeat percent 7 { s2 }
  }
>>





<c, g,>8 g,8\ff[ g, g,] c4 r
 r8 g,[ g, g,] c4 r r8 g,[ g, g,] c4 g, c g, c g c' g c' r g, r  c r \bar "|."
}





pizz = \markup{\italic "pizz."} 
arco = \markup{\italic "arco"} 
crescendo = \markup{\italic "cresc."} 



 basso = {
% \set Staff.instrumentName = "Basso."
 \set Staff.midiInstrument = "contrabass"
 \override MultiMeasureRest #'expand-limit = 1
 \compressFullBarRests
 \clef bass
 \key c \minor
 \time 2/4
 \repeat volta 2 {
 r8 g8\ff[ g g] ees2^\fermata r8 f[ f f] d2~ d2^\fermata 
 R2*12 % R2 R2   R2 R2 R2   R2 R2 R2  R2 R2 R2
 r8 b,8_\markup { \dynamic p \italic "cresc." }[ b, b,] c4\f r aes, r g, r4^\fermata
 r8 aes,8\ff[ aes, aes,] f,2~ f,2^\fermata 
R2*3 r8 g,8\p[ g, g,] c4 r R2*2 r8 g,\p[ g, g,] c4 r
 r8  c8\cresc[ c c] c4 r r8 c8[ c c] c4 r c4\!\sf r4
 c4\sf r c\sf r c\sf r c\sf r c\sf r c2\f~ c2~ c2~ c8[ c c c] g,2~ g,2~ g,2~ g,8[ g, c c] c2:8\ff c2:8 c2:8 c2:8 c4 r R2 d4 r
 R2*6  r8 bes,8\p[ bes, bes,] ees4 r R2*2 r8 bes,8[ bes, bes,] ees4 r R2*2 r8 bes,8[ bes, bes,] ees4 r
 R2*2 r8 c[ c c] f4 r R2*2 r8 ees[ ees ees] aes4 r R2 r8  a\cresc[ a a] a4 r r8 bes[ bes bes] bes4 r
 r8 ces'[ ces' ces'] ces'4 r r8 c'![ c' c'] c'4 r r8 c'[ c' c'] c'4 c'8[ c'\!]
 d'2\ff~ d'4 d ees4 r f r g r aes r bes r bes, r d4\ff f d f ees g f aes g bes aes c' bes bes, bes bes,
 ees2~ ees2~ ees2~ ees8 bes,8[ bes, bes,] ees2~ ees2~ ees2~ ees8 bes,8[ bes, bes,]
 ees4 r r8 bes,8[ bes, bes,] ees4 r r8 bes,8[ bes, bes,] ees4 r R2*2 }

 R2 r8 des8\ff[ des des] c2~ c2^\fermata
 R2*16% R2 R2 R2
% R2 R2 R2 R2
% R2 R2 R2 R2
% R2 R2 R2 R2 
 r4 g,4\p^\pizz c4 r g, r c r g, r c r R2 a,4 r
 d4 r g r d r g r d r g,2^\arco ~ g,2:8 a,2~ a,2:8 a,2~ a,2:8 bes,2~ bes,2:8
 bes,2_\markup { \italic "cresc." }~ bes,2:8 c2:8\f c2:8 c4 r r8 cis8[ cis cis] cis2:8 cis2:8 cis4 r
% \set crescendoText = \markup { \italic "più" \dynamic f } %\set crescendoSpanner = #'dashed-line
 r8 d8[_\markup { \italic "più" } d d] d4\f r r4 e8 e e4 fis8 fis fis4%\!
 r4 R2*2 r4 c'4~ c'4 a4\staccato fis\staccato d\staccato
 c4\staccato a,\staccato fis,\staccato d\staccato g,4 r R2*2
 r4 f'!4~ f'4 d'\staccato b\staccato g\staccato f\staccato d\staccato b,\staccato g,\staccato c4 r
 R2*2 g,2 aes, R2*2 g,2 aes, R2*2 bes,2 c R2*2
 des!2_\markup { \italic "dimin." } R2 ees2 R2 f2 R2 fis,2\p R2 fis,2_\markup { \italic "sempre più" \dynamic p } R2
 fis,2 R2 fis,2\pp R2 fis,2 R2
 fis,2 R2 fis,8\ff d[ d d] b,2 c2 a,2~ a,2 R2 b,2\pp R2 b,2 R2 b,2 R2 b,8\ff aes[ aes aes] f2~ f8 aes8[ aes aes]
 f2~ f8 aes[ aes aes] f aes[ aes aes] f aes[ aes aes] f[ aes aes aes] f g[ g g]
 ees2^\fermata r8 f[ f f] d2~ d2^\fermata R2 c4\p^\pizz r4 R2 c4 r4
 R2 b,4 r R2 b,4 r R2 c4 r b, r c r g, r c4_\markup { \italic "cresc." } r aes, r

 \cadenzaOn 
 g,4\ff^\arco
%s4 s2 s2 
r4^\fermata %s2 s4 \cadenzaOff
% \bar "|"
s2*4    \cadenzaOff
s2

 R2*3 r8 g,8\p[ g, g,]
 c8 aes_\markup { \italic "cresc." }[ aes aes] f d[ d d] b, aes,[ aes, aes,] g, g[ g g] c2:8\f c2~ c2:8 c2~
 c2:8 c4\sf r c\sf r c\sf r c\sf r c\sf r c\sf r c2\f~ c2~ c2~ c2:8 g,2~ g,2~ g,2~ g,8[ g, c c]
 c8\ff ees'[ ees' ees'] c' a[ a a] fis ees[ ees ees] c a,[ a, a,] c4 r R2 b,4 r 
 R2*6
 r8 g,8\p[ g, g,] c4 r4 
 R2*6
 r8 g,8[ g, g,] c4 r4 
 R2*6 % R2 R2  R2 R2 R2
 r8 c8[ c c] f4 r4 R2*2 r8 d8[ d d] g4 r4 R2
 r8  aes8\cresc[ aes aes] aes4 r r8 b[ b b] b4 r r8 d'[ d' d'] d'4 r4
 r8 d'[ d' d'] d'4 r r8 d'[ d' d'] d'4 r r4 d' r d' r d' r d'\! d'2\ff~ d'4 b c'4 r d' r e' r f' r g' r g r
 b,4 d b, d c e d f e g f a g g, g g,
 c2~ c~ c~ c8 g,[ g, g,] c2~ c~ c~ c8 g,[ g, g,] c4 r r8 g,[ g, g,] c4 r r8 g,[ g, g,]
 c2\sf~ c2:8 aes,!2\sf~ aes,2:8 e2\sf~ e2:8 f2\sf~ f2:8 f,8\ff f[ f f] f2:8 f2:8 f2:8 f4 r
 R2*3
 r8 fis,8\ff[ fis, fis,] fis, fis[ fis fis] fis2:8 fis2:8 fis2:8 fis4 r4 R2*3 g,4\f r4
 R2*3 g,4 r4
 R2*7
 aes4 bes g aes f g ees f
 d4 c b, c d c d e f e f g aes g a b c'2~ c' aes!~ aes ees~ ees f ees d f ees4\staccato r c\staccato r
 f4\staccato r d\staccato r g\staccato r g,\staccato r c\staccato r R2*2 ees4\staccato f\staccato g( ees) R2*2
 g,4\staccato a,\staccato b,( g,) R2*2 g,4\staccato a,\staccato b,( g,) R2*4 f4\sf( c) R2 f4( c)
 g4 r g, r c'4( g aes ees f c) R2 f4( c) f( c) g4 r g, r c4 r 
 R2*4
 r8 g,8[ g, g,] c8 g,[ g, g,]
 g,2:8 g,2:8 g,2:8 ees,2\ff^\fermata r8 f,[ f, f,] d,2~ d,2^\fermata 
 R2*8
 r8 g,8\ff[ g, g,] c4 r
 r8 g,[ g, g,] c4 r r8 g,[ g, g,] c4 g, c g, c g c' g c' r g, r c r \bar "|."
}






partiturUmbruch = {
  s2*17 \break
  s2*25 \break
}

struktur = {
 \time 2/4
 \key c \minor

 \set Score.markFormatter = #format-mark-box-alphabet

 s8^\markup{\fontsize #2 \bold "Allegro con brio"} s s4
 s2*20
 \mark\default % A
 s2*22
 \mark\default % B
 s2*15
 \mark\default % C
 s2*16
 \mark\default % D
 s2*19
 \mark\default % E
 s2*16
 \mark\default % F
 s2*15
 \mark\default % G
 s2*28
 \mark\default % H
 s2*15
 \mark\default  % I
 s2*11
 \mark #11 % K
 s2*19
 \mark\default % L
 s2*30
 \mark\default % M
 s2*25
 \mark\default % N
 s2*15
\cadenzaOn
 s2 % normale Noten
 s2*4 % Kadenz
\cadenzaOff
 s2 % halbe, damit der Takt richtig gezählt wird
 \mark\default % O

 s2*34
 \mark\default % P
 s2*28
 \mark\default % Q
 s2*15
 \mark\default % R
 s2*41
 \mark\default % S
 s2*36
 \mark\default % T
 s2*46
 \mark\default % U
 s2*14
 \mark\default % V


 
}



\header {
  title = "Symphony No. 5, I. Allegro con brio"
  composer = "Ludwig van Beethoven"
  opus = "Op. 67"
  source = "Mutopia Project (Stelios Samelis, adapted by Johannes Heinecke), after Breitkopf & Härtel, 1862-1865"
  copyright = "Public domain"
}


\score {
  \new StaffGroup { <<

    \new Staff = "one" \with { instrumentName = "Flauti" midiInstrument = "flute" } {
      \set Staff.shortInstrumentName = "Fl"
      <<
        \context Voice = "text"\struktur
        %\context Voice = "umbruch"\partiturUmbruch
        \context Voice = fl\flauti
      >>
    }

    \new Staff = "two" \with { instrumentName = "Oboi" midiInstrument = "oboe" } {
      \set Staff.shortInstrumentName = "Ob"
      \oboi
    }

    \new Staff = "three" \with { instrumentName = "Clarinetti in B♭" midiInstrument = "clarinet" } {
      \set Staff.shortInstrumentName = "Cl"
      \transposition bes
      \clarinetti
    }

    \new Staff = "four" \with { instrumentName = "Fagotti" midiInstrument = "bassoon" } {
      \set Staff.shortInstrumentName = "Fa"
      \fagotti
    }

    \new Staff = "five" \with { instrumentName = "Corni in E♭" midiInstrument = "french horn" } {
     \set Staff.shortInstrumentName = "Co"
     \transposition ees
     \cornies
    }

    \new Staff = "six" \with { instrumentName = "Trombe in C" midiInstrument = "trumpet" } {
      \set Staff.shortInstrumentName = "Tb"
      \trombec
    }

    \new Staff = "seven" \with { instrumentName = "Timpani in C–G" midiInstrument = "timpani" } {
      \set Staff.shortInstrumentName = "Ti"
      \timpani
    }

    \new PianoStaff <<
      \new Staff = "eight" \with { instrumentName = "Violino I" midiInstrument = "violin" } {
        \set Staff.shortInstrumentName = "Vi1"
        \violinoone
      }

      \new Staff = "nine" \with { instrumentName = "Violino II" midiInstrument = "violin" } {
        \set Staff.shortInstrumentName = "Vi2"
        \violinotwo
      }
    >>

    \new Staff = "ten" \with { instrumentName = "Viola" midiInstrument = "viola" } {
      \set Staff.shortInstrumentName = "Va"
      \viola
    }

    \new PianoStaff <<
      \new Staff = "eleven" \with { instrumentName = "Violoncello" midiInstrument = "cello" } {
       \set Staff.shortInstrumentName = "Vc"
       \violoncello
      }

      \new Staff = "twelve" \with { instrumentName = "Contrabasso" midiInstrument = "contrabass" } {
        \set Staff.shortInstrumentName = "Cb"
        \basso
      }
     >>
  >> }

  \layout {
    \context {
      \Staff \RemoveEmptyStaves
      %% To use the setting globally, uncomment the following line:
      %%\override VerticalAxisGroup #'remove-first = ##t
    }
  }
  \midi {
    \context{
      \Voice\remove "Dynamic_performer"
    }
  }
}

%{
\score {

 \unfoldRepeats

 \new StaffGroup {
 <<

 \new Staff = "one" {
 \flauti
 }

 \new Staff = "two" {
 \oboi
 }

 \new Staff = "three" {
 \transposition bes
 \clarinetti
 }

 \new Staff = "four" {
 \fagotti
 }

 \new Staff = "five" {
 \transposition ees
 \cornies
 }

 \new Staff = "six" {
 \trombec
 }

 \new Staff = "seven" {
 \timpani
 }

 \new PianoStaff <<
 \new Staff = "eight" {
 \violinoone
 }

 \new Staff = "nine" {
 \violinotwo
 }
 >>

 \new Staff = "ten" {
 \viola
 }

 \new PianoStaff <<
 \new Staff = "eleven" {
 \violoncello
 }

 \new Staff = "twelve" {
 \basso
 }
 >>

 >>
 }

 \midi { }

}
%}

\paper {
 after-title-space = 2\cm
 left-margin = 2.0\cm
 paper-width = 22\cm
}
