# Implementation Roadmap - M2 Completion Plan

## Current State (After Audio Sync Fix)
- ✅ Core score engine complete
- ✅ Audio pipeline working (transport + audio + synth synchronized)
- ✅ All 183 tests passing
- ✅ Basic UI scaffolding (score view, text editor, transport bar)
- ✅ File operations (New, Open, Save, Save As)
- ⚠️ Text editor - basic syntax highlighting, no real parsing
- ⚠️ Score engraving - placeholder implementation
- ❌ LilyPond parsing pipeline incomplete (no interpreter/document)
- ❌ Full playback testing not done

## Critical Missing Pieces

### 1. LilyPond Parsing Pipeline (HIGH PRIORITY)
**Status**: Partially built
**What exists**:
- Lexer (`euterpes/core/lilypond/lexer.py`) - Tokenizes LilyPond text
- Parser (`euterpes/core/lilypond/parser.py`) - Builds syntax tree
- Lexer and parser have good tests

**What's missing**:
- `Interpreter` class - Converts parse tree to Score model
- `Document` class - Holds text, tokens, tree, score, diagnostics
- `Writer` class - Converts Score back to LilyPond text
- Error recovery and diagnostics
- Property tests for lossless round-tripping

**Why it matters**: Without this, users can't edit LilyPond text and see the score update

**Estimated effort**: 2-3 days
**Tests needed**:
- Corpus of 10+ LilyPond files (simple note, chords, tuplets, repeats, etc.)
- Property test: `parse → interpret → write` returns exactly the input
- Parser never raises on arbitrary text (fuzz test)
- After any edit, untouched notes stay the same (edit property test)

### 2. Score Engraving Improvements (MEDIUM PRIORITY)
**Status**: Basic placeholder
**Current limitations**:
- Notes don't have accidentals
- No ledger lines
- No beam groups
- No tuplet brackets
- Stem directions sometimes wrong
- No collision handling

**To implement**:
- Accidental placement with bar rules (F#/B♭ rules)
- Ledger lines for high/low notes
- Beam groups and correct flagging
- Tuplet brackets and labels
- Proper stem direction logic
- Collision avoidance for note heads

**Why it matters**: The score should look professional, not like a sketch

**Estimated effort**: 1-2 days
**Tests needed**:
- Golden display lists for test scores (5 pieces)
- Layout invariants: pitch order, x monotonicity, no overflow
- Accidental placement tests

### 3. Text-Score Integration (MEDIUM PRIORITY)
**Status**: Partially done
**Current issues**:
- Text updates don't trigger score refresh
- Parser not wired up (falls back to demo score)
- No click-to-highlight back from text to score
- No diagnostics display

**To implement**:
- Wire text change → parse → update score
- Debounce typing (300ms is good)
- Display parse errors/diagnostics in status bar
- Highlight clicked note in text editor (partly done)
- Scroll text editor to show clicked note

**Why it matters**: The text and score must stay in sync for editing to work

**Estimated effort**: 1 day
**Tests needed**:
- Offscreen UI test: type note, see it appear in score
- Click on score, text highlights (partly done)
- Diagnostics show parse errors

### 4. Metronome Integration (LOW PRIORITY FOR M2)
**Status**: Architecture exists, not fully tested
**Current issues**:
- Metronome dialog exists but may not be fully wired
- Standalone metronome not tested end-to-end
- Click sounds may not be audible

**To implement**:
- Test metronome with real audio
- Ensure clicks are loud enough
- Test tempo changes
- Test count-in
- Test loop regions

**Estimated effort**: 1 day
**Tests needed**:
- Standalone metronome produces audible clicks
- Tempo changes work
- Loop region wraps correctly

### 5. UI Polish (ONGOING)
**Current issues**:
- Font choices not optimal
- Spacing could be better
- No zoom/scroll properly implemented
- Status bar messages need work
- Window size/state not saved

**To implement**:
- Use better fonts for musical notation
- Improve margins and padding
- Implement proper zoom with Ctrl+Wheel
- Save window geometry in settings
- Better status bar messages
- Keyboard shortcuts help

**Estimated effort**: 1-2 days (ongoing)

## Implementation Order

1. **Phase 1 (1-2 days)**: Wire up text-score integration
   - Implement basic Interpreter to convert parse tree to Score
   - Create Document class
   - Hook text changes to trigger score refresh
   - Display diagnostics

2. **Phase 2 (1 day)**: Improve engraving
   - Add accidentals
   - Add ledger lines  
   - Improve stem directions
   - Add basic beam grouping

3. **Phase 3 (1 day)**: Test everything end-to-end
   - Launch executable, test playback
   - Test text editing
   - Test file operations
   - Test metronome
   - Verify audio quality

4. **Phase 4 (ongoing)**: Polish
   - UI improvements
   - Better error messages
   - Keyboard shortcuts
   - Settings persistence

## Success Criteria for M2

Before M2 is done:
- [ ] User can type LilyPond text and see score update live
- [ ] User can click note in score, text highlights
- [ ] User can play the score and hear audio
- [ ] User can save and open .ly files
- [ ] Metronome works independently and with playback
- [ ] No crashes on common operations
- [ ] Score looks reasonably professional (not sketch-like)
- [ ] 85%+ test coverage
- [ ] All CI checks pass (ruff, mypy, pytest, architecture)

## For Next Session

Start with this order:
1. Create basic Interpreter class (convert parse tree → Score)
2. Create Document class (holds everything the UI needs)
3. Wire text change signal to call parse_document
4. Display diagnostics
5. Test with real LilyPond files
6. Improve engraving
7. End-to-end playback test
8. Polish UI

This will get the app to a point where it can actually be used for editing and playing music.

## Known Limitations to Accept for M2

- No LilyPond preview (requires LilyPond installed)
- No MusicXML import yet
- No practice mode yet (M5+)
- No microphone input (M6+)
- No scan/OCR (M7+)
- No cross-staff beams
- No slurs or ties drawn
- No lyrics
- No MIDI input (M5)
- No complex tuplets

These are all fine for a first release - they can wait for later milestones.
