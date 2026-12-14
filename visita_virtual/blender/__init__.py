# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender side of the virtual visit.

``jobs.py`` is plain Python (runs inside IngeTrazo): it builds the Blender jobs through IngeTrazo's core and
Render Studio's job writer and runs Blender. ``*_bpy.py`` are the scripts Blender itself runs (``bpy`` only; never
imported from here).
"""
