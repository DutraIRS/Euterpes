"""Global Manim configuration for Euterpes video demonstrations."""

from manim import *

# Video Quality Defaults
# Change these to modify rendering for all scripts

# Resolution and frame rate
CONFIG = {
    # Quality preset: "low" (480p, 15fps), "medium" (720p, 30fps), "high" (1080p, 60fps)
    "quality": "medium",
    
    # Explicit resolution (overrides quality preset)
    "pixel_height": 720,
    "pixel_width": 1280,
    "frame_rate": 30,
    
    # Output settings
    "output_file": "euterpes_demo",
    "media_dir": "output",
    
    # Rendering options
    "preview": True,  # Show video preview after rendering
    "save_last_frame": True,
    "write_to_movie": True,
    
    # Text and font settings
    "font": "Poppins",  # Modern, friendly font
    "font_size": 48,
    
    # Colour scheme (Euterpes brand)
    "text_color": "#1a1a1a",  # Dark text
    "accent_color": "#7c3aed",  # Purple accent
    "background_color": "#ffffff",  # White background
    "code_background": "#f5f5f5",  # Light gray for code
}

# Eulterpes brand colours
EUTERPES_PURPLE = "#7c3aed"
EUTERPES_LIGHT_PURPLE = "#c4b5fd"
EUTERPES_GRAY = "#f5f5f5"
EUTERPES_DARK = "#1a1a1a"
EUTERPES_WHITE = "#ffffff"

# Default scene settings for all Euterpes videos
class EuterpesManimConfig:
    """Base configuration for all Euterpes Manim scenes."""
    
    pixel_height = CONFIG["pixel_height"]
    pixel_width = CONFIG["pixel_width"]
    frame_rate = CONFIG["frame_rate"]
    background_color = CONFIG["background_color"]
    text_color = CONFIG["text_color"]
    
    # Audio sync settings
    audio_sync_enabled = True
    audio_offset = 0.5  # seconds
    
    # Animation timing (in seconds)
    standard_animation_duration = 1.0
    text_intro_duration = 0.5
    text_exit_duration = 0.3
    
    # Font sizes
    title_size = 72
    section_size = 48
    body_size = 36
    code_size = 32
