# Euterpes 0.1.0 - Installation and Testing Guide

## [OK] First Version Build Complete

Your portable Windows distribution is ready in `dist/Euterpes/`.

### Quick Start

1. **Run the app:**
   ```
   dist\Euterpes\Euterpes.exe
   ```

2. **What to expect:**
   - Main window opens with Euterpes UI (PySide6 application)
   - Ready to test music notation features
   - All core music engine features working (176 tests passing)

### Distribution Contents

```
dist/Euterpes/
├── Euterpes.exe          # Main executable (run this!)
└── _internal/            # All runtime dependencies bundled
    ├── PySide6 DLLs      # GUI framework
    ├── NumPy libraries   # Audio DSP
    ├── Python runtime    # Python 3.11+ embedded
    └── All dependencies  # Fully self-contained
```

### Installation Methods

#### Option A: Portable (Current - Recommended for Testing)
- No installation needed
- Run `dist/Euterpes/Euterpes.exe` directly
- Fully self-contained with all dependencies
- **Size:** ~350 MB

#### Option B: Create Windows Installer
To build an installer (.msi), use Inno Setup:
```powershell
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" packaging/installer.iss
```

#### Option C: Python Virtual Environment
If you prefer running from source:
```powershell
.venv\Scripts\python -m euterpes
```

### Testing the Build

The executable bundles:
- ✓ PySide6 (Qt GUI framework)
- ✓ NumPy (audio DSP)
- ✓ sounddevice (audio output)
- ✓ mido + python-rtmidi (MIDI)
- ✓ All Euterpes modules

### Troubleshooting

**"Cannot find _internal/library.zip"**
- Ensure you're running from the dist/Euterpes folder
- Never move Euterpes.exe away from the _internal folder

**Audio not working**
- Check Windows audio settings
- Ensure speakers are enabled
- Try MIDI output if audio fails

**UI not rendering**
- Verify PySide6 is included in _internal folder
- Try running from Command Prompt to see error messages

### Next Steps

After testing the portable version:

1. **Provide feedback** on features that work/don't work
2. **Report bugs** with steps to reproduce
3. **Build installer** when ready for wider testing:
   ```powershell
   # Install Inno Setup first, then:
   "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" packaging/installer.iss
   ```

### Roadmap (What's Coming)

**Version 0.1 M2 (UI Development)**
- Live engraver (convert Score to visual notation)
- Score view (render music notation on screen)
- Text editor with LilyPond syntax highlighting
- File operations (new, open, save, recent files)
- Playback with cursor following

**Version 0.1 M3 (Integrations)**
- LilyPond bridge (PDF export, preview)
- More comprehensive testing

### Build Information

- **Build Date:** 2024
- **Version:** 0.1.0
- **Python:** 3.11+
- **Platform:** Windows (64-bit)
- **Status:** ✓ All 176 tests passing
- **Coverage:** 77%

### For Developers

If modifying code, rebuild with:
```powershell
# Update version info
.venv\Scripts\python packaging/make_version_info.py > build/version_info.txt

# Rebuild with PyInstaller
.venv\Scripts\python -m PyInstaller packaging/euterpes.spec
```

---

**Questions?** Check [NEXT_STEPS.md](./NEXT_STEPS.md) for detailed development roadmap.
