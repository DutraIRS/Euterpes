# Euterpes website and UI documentation

## Website structure

The Euterpes website is generated from Python and published at [euterpes.github.io](https://github.com/DutraIRS/Euterpes).

### Files
- **`tools/website.py`** - Main site generator
- **`tools/build_site.py`** - Build script
- **`tools/site_locales/`** - Translations for site content
- **`website/`** - Generated HTML output (committed to repo)
- **`website/index.html`** - Main page (minified)
- **`website/assets/`** - Lyre icon, screenshots, favicons

### Pages
- **Index (home)** - Feature overview, download buttons, getting started
- **Documentation** - Multilingual docs at `/docs/`
- **Language versions** - 11 languages: English, Arabic, German, Spanish, French, Italian, Japanese, Korean, Portuguese (Brazil), Russian, Chinese Simplified

### Key features
- **Responsive design** - Works on desktop, tablet, phone
- **Light/dark theme toggle** - Respects system preference
- **Language selector** - Easy language switching
- **Performance** - Minified HTML, inlined critical CSS
- **Static site** - No backend required, GitHub Pages compatible

## Euterpes UI design

### Current architecture (from `euterpes/ui/main_window.py`)

The Euterpes UI follows a **ZettelApp-inspired layout** with pages for different tasks:

```
┌─────────────────────────────────────────────┐
│  ☰ Euterpes                                 │  ← Navigation header
├────────────────────────────────────────────┐│
│    │                                       ││
│ W  │   Text Editor (LilyPond source)      ││  ← Main content area
│ R  │                                       ││
│ I  │───────────────────────────────────────││
│ T  │   Score Preview (live rendering)     ││
│ E  │                                       ││
├────┤────────────────────────────────────────┤
│ P  │   Practice Panel & Playback           │
│ R  │                                       │
│ A  │   Piano Keyboard                      │
│ C  ├────────────────────────────────────────┤
│ T  │  🔉 Volume  🎙️ Mic  ⏯️  Playback controls
│ I  │                                       │
│ S  │   Transport Bar                       │
│ E  ├────────────────────────────────────────┤
│    │   Other pages (Tuner, Metronome)     │
│    │                                       │
└────┴────────────────────────────────────────┘
```

### Pages
1. **Write** - Text editor beside score preview
2. **Practice** - Score with practice panel and keyboard
3. **Tuner** - Reference tone, pitch detection
4. **Metronome** - Time keeper with score-aware timing

### Design principles
- **Text-first** - LilyPond source is the canonical document
- **Live feedback** - Score updates as text changes
- **Keyboard-friendly** - Navigation via keyboard shortcuts
- **Clear hierarchy** - Important controls are visible and grouped
- **Accessibility** - Keyboard navigation, semantic HTML, ARIA labels

## Comparison with ZettelApp

Both Euterpes and ZettelApp follow similar **multi-panel UI patterns**:

| Aspect | ZettelApp | Euterpes |
|--------|-----------|----------|
| **Layout** | Sidebar + center + right panel | Rail + main area + transport |
| **Text editing** | Note markdown | LilyPond score text |
| **Preview** | Live note with links | Live score rendering |
| **Workflow** | Write → Suggest → Link | Write → Play → Practice |
| **Sidebar** | Note list, navigation | Page selector (rail) |
| **Right panel** | Link suggestions, graph | Keyboard, practice controls |
| **Theme** | Light/dark + accent color | Light/dark (system-aware) |
| **Typography** | Clear hierarchy | Clear hierarchy |
| **Accent color** | Varies | Purple (#7c3aed) |

Both avoid:
- Cluttered toolbars
- Hidden features in submenus
- Unnecessary animations
- Overly complex layouts

Both prioritise:
- Keyboard shortcuts
- Text as a first-class entity
- Real-time preview
- Offline operation

## Screenshots and assets

### Current screenshot
- **`website/assets/score-preview.png`** (25.5 KB)
  - Shows live score canvas rendering
  - Two staves (treble and bass)
  - Welcome score example
  - Quality: Good for web

### Additional screenshots needed
For feature completeness, consider adding:

| Feature | Screenshot | Purpose |
|---------|------------|---------|
| Full window | Main UI with all panes | Hero/feature showcase |
| Write mode | Editor and preview side-by-side | Tutorial/getting-started |
| Practice mode | Keyboard and practice panel | Feature highlight |
| Theme comparison | Light and dark themes | Settings/preferences |
| Graph/metadata | (If implemented) | Advanced features |

### Screenshot capture tips
1. **Resolution** - Capture at 1920×1080 (16:9)
2. **Content** - Use simple, recognizable example (C major scale, etc.)
3. **Theme** - Capture both light and dark versions
4. **Cropping** - Show relevant panes, hide window chrome
5. **Format** - PNG for lossless, 25-100 KB file size
6. **Naming** - e.g., `score-preview.png`, `practice-mode.png`, `tuner-light.png`

## Maintenance notes

### Website update process
1. Edit content in Python files or `.ly` examples
2. Run `python tools/build_site.py`
3. Verify output in `website/` directory
4. Commit to repo (GitHub Pages auto-publishes)

### Documentation
- Docs are in `docs/` (markdown)
- Translations in `docs/locales/`
- Generated as static pages in `website/docs/`
- Update via PRs on GitHub

### Theme and styling
- CSS in `website/style.css` (minified)
- Rational theme imported from CDN
- Light/dark colors defined in CSS variables
- Modify sparingly (affects all locales)

## Future improvements

Potential enhancements:
1. **More interactive demos** - Embedded audio playback examples
2. **Comparison table** - Euterpes vs other music notation editors
3. **Blog/news section** - Announcements and release notes
4. **Video embeds** - Link to YouTube tutorials
5. **Community showcase** - User-created scores
6. **Localization completeness** - Finish translations for underrepresented languages
