"""Euterpes Manim video script package.

This package contains animated video content for Euterpes tutorials and demonstrations.

Modules:
    common: Base scene classes and utilities (EuterpesManimScene, TitleScene, etc.)
    
Example:
    To create a new video script:
    
    >>> from common import EuterpesManimScene, EUTERPES_PURPLE
    >>> 
    >>> class MyVideoScene(EuterpesManimScene):
    ...     def construct(self):
    ...         title = self.add_title("My Title")
    ...         self.wait(2)
    
    Then render with:
    >>> manim -pql scripts/my_script.py MyVideoScene
"""

from .common import EuterpesManimScene, TitleScene

__all__ = ["EuterpesManimScene", "TitleScene"]
