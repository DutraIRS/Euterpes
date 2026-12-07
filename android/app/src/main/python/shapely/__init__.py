"""The part of ``shapely`` RapidOCR uses, in pure Python: a polygon's area and perimeter.

``shapely`` has no Android build for Chaquopy's Python, so this package stands in for it inside
the app. RapidOCR asks only how far to grow each box of words it finds: its area over its
perimeter (``shapely.geometry.Polygon``).
"""
