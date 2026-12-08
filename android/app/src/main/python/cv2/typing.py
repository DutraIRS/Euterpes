"""The names of ``cv2.typing`` homr writes in its annotations, for the app's own ``cv2``."""

from typing import Any

import numpy as np
from numpy.typing import NDArray

MatLike = NDArray[np.generic]
Rect = tuple[int, int, int, int]
RotatedRect = tuple[tuple[float, float], tuple[float, float], float]
Point = tuple[int, int]
Scalar = Any
