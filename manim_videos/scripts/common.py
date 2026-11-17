"""Shared utilities and scene templates for Euterpes Manim videos."""

from manim import *

# Euterpes brand colours
EUTERPES_PURPLE = "#7c3aed"
EUTERPES_LIGHT_PURPLE = "#c4b5fd"
EUTERPES_GRAY = "#f5f5f5"
EUTERPES_DARK = "#1a1a1a"
EUTERPES_WHITE = "#ffffff"


class EuterpesManimScene(Scene):
    """Base scene class with Euterpes styling and utilities."""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_colors()
    
    def set_colors(self):
        """Apply Euterpes color scheme."""
        self.camera.background_color = EUTERPES_GRAY
    
    def add_title(self, text: str, duration: float = 1.0):
        """Add an animated title to the scene."""
        title = Text(text, font_size=56, color=EUTERPES_DARK)
        title.to_edge(UP, buff=0.5)
        self.play(Write(title), run_time=duration)
        return title
    
    def add_section(self, text: str, duration: float = 0.8):
        """Add an animated section heading."""
        section = Text(text, font_size=48, color=EUTERPES_PURPLE)
        section.to_edge(UP, buff=0.3)
        self.play(Write(section), run_time=duration)
        return section
    
    def add_centered_text(self, text: str, font_size: int = 36):
        """Add centered text to screen."""
        t = Text(text, font_size=font_size, color=EUTERPES_DARK)
        self.play(Write(t), run_time=0.8)
        return t
    
    def wait_and_fade(self, duration: float = 2.0):
        """Wait and then fade out all objects."""
        self.wait(duration)
        for mob in self.mobjects[:]:
            self.play(FadeOut(mob), run_time=0.5)


class TitleScene(EuterpesManimScene):
    """Standard title scene for video series."""
    
    def construct(self):
        """Create a title screen with Euterpes branding."""
        # Purple background accent
        accent_bar = Rectangle(
            width=self.camera.frame_width,
            height=0.5,
            fill_color=EUTERPES_PURPLE,
            fill_opacity=1,
            stroke_width=0
        )
        accent_bar.to_edge(UP)
        self.add(accent_bar)
        
        # Title
        title = Text("Euterpes", font_size=72, color=EUTERPES_PURPLE, weight=BOLD)
        title.shift(UP * 1.5)
        
        # Subtitle
        subtitle = Text("Write, hear and practise music", font_size=36, color=EUTERPES_DARK)
        subtitle.shift(DOWN * 0.5)
        
        # Animated entrance
        self.play(Write(title), run_time=1.5)
        self.play(Write(subtitle), run_time=1.0)
        self.wait(2)
