# Storyboard templates for Euterpes video scripts

This directory contains visual planning for video animations before code is written.

## Why storyboard?

Storyboarding helps:
1. **Plan pacing** - See where narration, music, and animation sync
2. **Identify problems** - Spot flow issues before rendering expensive animations
3. **Team communication** - Share vision with collaborators
4. **Script refinement** - Adjust narration timing to animation length

## Storyboard format

Each storyboard is a markdown file with:
- **Scene number** and **duration**
- **Visual description** (what appears on screen)
- **Narration** (voiceover text, if any)
- **Music/sound** (cues for audio mixing)
- **Animation notes** (Manim techniques used)

### Template

```markdown
# [Video Title] Storyboard

**Total duration:** X minutes X seconds
**Music:** [Title] by [Artist]
**Languages:** English (primary), [others]

## Scene 1: [Title] (0:00–0:05)

**Visual:**
- Purple background with Euterpes logo (centered)
- Text slides in from bottom: "Welcome to Euterpes"

**Narration:**
> Welcome to Euterpes, a free music score editor built around LilyPond.

**Music:**
- Fade in intro track (uplifting orchestral)

**Animation notes:**
- Logo: use Write() animation
- Text: fade in with AnimationGroup
- Duration: exactly 5 seconds for music sync

---

## Scene 2: [Title] (0:05–0:20)

**Visual:**
- Split screen: LilyPond text on left, rendered score on right
- Text updates as score refreshes

**Narration:**
> The LilyPond text is your source of truth. As you type, Euterpes 
> parses it and shows the score live.

**Music:**
- Continue intro track (quieter for narration)

**Animation notes:**
- Use CodeBlock for text display
- Use SyncedAnimation to show real-time score updates
- Sync with narration: pause at "source of truth" (0:10)

---

[Continue for each scene...]

## Timing spreadsheet

| Scene | Duration | Cumulative | Narration? | Music | Key animation |
|-------|----------|------------|-----------|-------|---|
| 1. Intro | 5s | 0:05 | Yes | Intro theme | Write + Fade |
| 2. Text sync | 15s | 0:20 | Yes | Background | CodeBlock + Sync |
| 3. Playback | 20s | 0:40 | No | Tutorial track | Play icon animation |
```

## Example storyboards

### "Getting Started" (5-minute video)

0:00–0:30 - Title and intro
- Euterpes logo animation
- "Learn to write your first score in 5 minutes"

0:30–1:30 - Create a new score
- Menu navigation animation
- File browser
- Welcome score opens

1:30–2:30 - Edit the score text
- Text editor highlighting
- Score preview updates
- Narration explains syntax

2:30–4:00 - Playback and practice
- Play button animation
- Notes highlight as they play
- Metronome and practice mode

4:00–4:30 - Next steps
- Link to documentation
- "Thank you" message
- Call to action

## Storyboard checklist

Before starting animation coding:
- [ ] Total duration matches video goal
- [ ] Pacing feels right (not too fast, not too slow)
- [ ] Narration aligns with visuals
- [ ] Music choices fit mood
- [ ] Transitions between scenes are smooth
- [ ] Key features are visible and explained
- [ ] No scene is longer than 30 seconds
- [ ] Text is readable (font size, contrast)

## Tools for storyboarding

### Digital tools
- **Draw.io** (free, web-based) - Quick sketches and diagrams
- **Figma** (free tier) - Professional mockups
- **Powerpoint/Keynote** - Simple slide-based storyboards
- **Miro** (free tier) - Collaborative whiteboarding

### Traditional
- **Paper and pencil** - Quick sketches
- **Flipbook style** - Draw each scene on a separate page
- **Index cards** - One scene per card, easy to rearrange

## From storyboard to code

1. **Review and approve** storyboard with team
2. **Create Manim script** in `scripts/[video_name].py`
3. **Follow storyboard scenes** in `construct()` method
4. **Match timings** (use `self.wait()` to hit target duration)
5. **Render and review** - Verify against storyboard
6. **Iterate** - Adjust animations and timings as needed

## Collaboration

### Sharing storyboards
- Commit markdown storyboards to this directory
- Use `.gitignore` for image files (download from Draw.io/Figma as needed)
- Comment in GitHub issues for feedback

### Template-based creation
1. Copy this template to `[video_name].md`
2. Fill in visual descriptions
3. Write narration script
4. Mark music and animation cues
5. Share for review before animation work
