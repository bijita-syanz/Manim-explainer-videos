"""Shared look for every scene of the zeta video.

Rules: black background, all text and math pure white (build it with T, M, X),
color only on graphics.
"""
import os
import sys

from manim import *

# Draft mode: `manim -ql ...` or ZETA_DRAFT=1 renders small and fast.
# Final mode (default, e.g. `manim -qh ...`): 1920x1080 at 30 fps.
DRAFT = (os.environ.get("ZETA_DRAFT") == "1"
         or "-ql" in sys.argv
         or any(a in ("--quality=l", "-q=l") for a in sys.argv)
         or any(a == "l" and sys.argv[i - 1] in ("-q", "--quality")
                for i, a in enumerate(sys.argv) if i > 0))

config.background_color = "#000000"
if DRAFT:
    config.pixel_width = 854
    config.pixel_height = 480
    config.frame_rate = 15
else:
    config.pixel_width = 1920
    config.pixel_height = 1080
    config.frame_rate = 30

TXT = WHITE
GFX_YELLOW = "#FFD700"
GFX_BLUE = "#58C4DD"
GFX_RED = "#FC6255"
GFX_GREEN = "#83C167"

# Safe frame limits (x within +-7, y within +-3.8)
MAX_W = 13.0
MAX_H = 7.2

# Minimum readable sizes (Manim font_size units)
FS_TITLE = 56
FS_BODY = 40
FS_SMALL = 32


def T(s, **kw):
    kw["color"] = WHITE
    kw.setdefault("font_size", FS_BODY)
    return Text(s, **kw)


def M(*s, **kw):
    kw["color"] = WHITE
    return MathTex(*s, **kw)


def X(s, **kw):
    kw["color"] = WHITE
    return Tex(s, **kw)


def fit(mob, max_w=MAX_W, max_h=MAX_H):
    """Shrink a mobject so it stays inside the safe frame."""
    if mob.width > max_w:
        mob.scale_to_fit_width(max_w)
    if mob.height > max_h:
        mob.scale_to_fit_height(max_h)
    return mob


def title(s):
    """White title at the top edge."""
    t = T(s, font_size=FS_TITLE)
    fit(t)
    t.to_edge(UP, buff=0.5)
    return t


def white_axes(**kw):
    """Minimal white axes with arrow tips and white tick numbers."""
    axis_config = kw.pop("axis_config", {})
    axis_config.setdefault("color", WHITE)
    axis_config.setdefault("stroke_width", 2)
    axis_config.setdefault("include_tip", True)
    axis_config.setdefault("tip_length", 0.2)
    axis_config.setdefault("decimal_number_config", {"color": WHITE, "num_decimal_places": 0})
    axis_config.setdefault("font_size", FS_SMALL)
    return Axes(axis_config=axis_config, **kw)


def is_prime(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True


# Imaginary parts of the first non-trivial zeros (real part one half)
ZETA_ZEROS = [14.134725, 21.022040, 25.010858, 30.424876, 32.935062,
              37.586178, 40.918719, 43.327073, 48.005151, 49.773832]


class BaseScene(Scene):
    def setup(self):
        self.camera.background_color = "#000000"
