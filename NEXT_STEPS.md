# Implementation Roadmap - What's Next

## Current State: Version 0.1 Alpha
- Core music engine: ✓ Complete
- 176 tests passing
- Ready for local testing and development

## Immediate Next Steps (M2 continued)

### Phase 1: Live Engraver (1-2 weeks)
**Goal**: Render a Score to screen coordinates and glyphs

**Tasks**:
1. Create `euterpes/core/engraving/` module
   - Layout engine: measure positions, staff spacing, line width limits
   - Glyph mapper: use Bravura.json for note heads, rests, accidentals, clefs
   - Stem drawer: position and length calculation
   - Beam drawer: group beams and position them
   - Accidental placement: avoid collisions with note heads

2. Output format: Display list with:
   - Glyphs (position, codepoint, scale)
   - Lines (staff lines, bar lines, beams)
   - Curves (slurs, ties) - placeholder for now
   - Metadata: note positions, time positions for cursor

3. Golden files: Capture display lists for 5 test scores
   - Score with time/key/clef changes
   - Multi-staff score (piano)
   - Score with tuplets and varied rhythm
   - Score with repeats
   - Single whole note (simplest case)

4. Layout invariants (testable):
   - Higher pitch sits higher on staff ✓
   - X increases monotonically with time within a system ✓
   - No measure exceeds line width ✓
   - Constant-speed: X distance is linear in seconds (±0.01 staff space)

**Tests to add**: 
- `tests/core/test_engraving.py` - unit tests for each component
- `tests/core/test_layout_invariants.py` - property tests

### Phase 2: Score View (1 week)
**Goal**: Paint the display list on screen with Bravura font

**Tasks**:
1. Update `euterpes/ui/score_view.py`:
   - Load Bravura.otf and cache it
   - Paint glyphs: use Qt's font rendering for music symbols
   - Paint staff lines: 5-line staffs
   - Paint bar lines and repeat signs
   - Paint the cursor: vertical line following playback

2. Mouse and keyboard selection:
   - Click on a note → show its text position (highlight it in text editor)
   - Ctrl+Shift+Click → select range

3. Zoom in/out with Ctrl+Mouse wheel

4. Test UI behavior without opening a window (offscreen test)

**Tests to add**:
- `tests/ui/test_score_view.py` - offscreen rendering tests
- Verify: score appears, notes are clickable, cursor follows play head

### Phase 3: Text Editor (1 week)
**Goal**: LilyPond text editing in a text widget

**Tasks**:
1. Add `euterpes/ui/text_editor.py`:
   - Syntax highlighting using Pygments
   - Diagnostic underlines (red for errors)
   - Bracket matching

2. Text-to-score synchronization:
   - On text change: parse after 500ms debounce
   - Build new score
   - Update score view on main thread

3. Click in score → scroll text editor to that note
4. Command palette for quick actions (future: insert note, etc.)

**Tests to add**:
- `tests/ui/test_text_editor.py` - text changes update score
- Offscreen test: type a note, see it appear in score

### Phase 4: File Operations (3 days)
**Goal**: New, open, save, recent files

**Tasks**:
1. Update `euterpes/settings.py`:
   - Recent files list (last 10)
   - Last open directory
   - Font size, zoom level

2. `euterpes/ui/main_window.py` menu bar:
   - File → New (empty score)
   - File → Open (dialog, .ly files)
   - File → Save / Save As
   - File → Recent Files
   - View → Reset Zoom
   - Help → About, Documentation

3. Document format: Plain `.ly` files
   - If file has no score/version: add skeleton
   - Preserve all text, only change events

**Tests to add**:
- Round-trip: open file, make change, save, re-open, verify

### Phase 5: Constant-Speed Layout (3 days)
**Goal**: Option to space measures by time instead of content

**Tasks**:
1. Add to `TimeTransport`: speed scale (pixels per second)
2. Layout engine conditional: 
   - If constant-speed: measure width = duration × speed
   - Otherwise: measure width based on content
3. UI toggle in view menu
4. Test: measure widths match duration ratios

### Phase 6: Cursor Following (2 days)
**Goal**: Visual feedback during playback

**Tasks**:
1. Update score view to track transport position
2. Draw vertical line at current position
3. Auto-scroll if cursor leaves visible area
4. Visual effects: highlight current bar, dim future bars (optional)

**Tests**:
- Offscreen: play score, verify cursor moves
- Verify cursor position matches transport time

### Phase 7: Windows Packaging (3 days)
**Goal**: Ship as folder, ZIP, installer, and MSIX

**Tasks**:
1. Update `packaging/build.ps1`:
   - PyInstaller one-folder build
   - Create portable ZIP
   - Run Inno Setup installer builder
   - Sign with self-signed cert or Microsoft Store cert (future)

2. Create GitHub Actions workflow (`release.yml`):
   - On `v0.1*` tag: build packages
   - Upload to releases page
   - Publish MSIX to Microsoft Store (manual review)

3. Test on clean machine:
   - Installer works
   - App launches
   - Self-test passes
   - File operations work (open, save)

### Phase 8: M3 - LilyPond Bridge (1 week)
**Goal**: PDF export and engraved preview

**Tasks**:
1. `euterpes/adapters/lilypond.py`:
   - Find LilyPond in PATH or common folders
   - If not found: show download link
   - Write score as LilyPond to temp file
   - Run with timeout and capture stderr
   - Parse SVG output for preview

2. File → Export PDF menu
3. File → Preview menu (opens LilyPond-engraved preview)
4. Click on preview → shows text position (via SVG click map)

5. Oracle test: for each test score:
   - Our playback timing vs. LilyPond's \midi timing
   - Our pitch reading vs. LilyPond's lilypond2musicxml reading
   - Allowed delta: ±0.1 semitone, ±50ms

**Tests**:
- Round-trip: our text → LilyPond → PDF file exists
- Oracle: our perf vs LilyPond \midi agree

## Coverage Target

| Phase | UI Coverage | Total | Action |
|-------|-------------|-------|--------|
| Now | 77% | 77% | Add UI tests |
| M2 End | 90% | 90% | Add M3 tests |
| M3 End | 92% | 92% | Ready for 0.1 release |

## Estimated Timeline

- **This week**: Phases 1-2 (live engraver, score view)
- **Next week**: Phases 3-5 (text editor, files, constant-speed)
- **Week 3**: Phases 6-7 (cursor, packaging)
- **Week 4**: Phase 8 (LilyPond bridge)

**Version 0.1 Launch**: End of week 4 (via GitHub releases)

## Principles to Keep

1. **Text is truth** - all edits via text, never mutate score model
2. **Layering** - no UI imports in core/dsp/adapters
3. **Testability** - offscreen tests for UI behavior
4. **Quality gates** - 85% coverage, ruff, mypy strict, golden files
5. **Golden files** - capture and diff display lists for regression detection

## Branch Strategy

Create feature branches for each phase:
```
git checkout -b feat/live-engraver
git checkout -b feat/score-view
git checkout -b feat/text-editor
...
```

Each PR should:
1. Have new tests
2. Pass all 176 existing tests
3. Update CHANGELOG.md
4. Update or link to PLAN.md if decisions change
5. Have clear commit messages

---

**Let's build this! Start with Phase 1 (live engraver) next.**
