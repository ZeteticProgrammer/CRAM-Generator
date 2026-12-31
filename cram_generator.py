#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CRAM Generator — Tkinter UI with an optimized native C++ search core.
Shape modes: Square, Circle, and Custom (a block-by-block shape editor).
Run: python cram_generator.py
Requires Python 3.10+, Tkinter, and a C++17 compiler (g++ or clang++).
The C++ library is compiled automatically on first launch.
"""
from __future__ import annotations

import colorsys
import copy
import ctypes
import hashlib
import json
import math
import os
import platform
import queue
import random
import shutil
import subprocess
import sys
import threading
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

try:
    from cram_blueprint import open_blueprint_import
except Exception:
    open_blueprint_import = None

CODES = {
    "p19": [683, 11], "p35": [683, 7], "p11": [683, 16], "p7": [683, 19],
    "p49": [683, 13], "p50": [683, 15], "p56": [683, 12], "p52": [683, 14],
    "p13": [683, 21], "p14": [683, 22], "p28": [683, 10], "p44": [683, 6],
    "c17": [694, 13], "c33": [694, 7], "c18": [694, 9], "c34": [694, 3],
    "c9": [694, 18], "c5": [694, 20], "c10": [694, 23], "c6": [694, 17],
    "c24": [694, 10], "c20": [694, 8], "c40": [694, 0], "c36": [694, 4],
    "c19": [693, 4], "c35": [693, 10], "c11": [693, 14], "c7": [693, 12],
    "c49": [693, 23], "c50": [693, 20], "c56": [693, 17], "c52": [693, 18],
    "c13": [693, 3], "c14": [693, 13], "c28": [693, 7], "c44": [693, 9],
    "c15": [666, 3], "c51": [666, 21], "c60": [666, 19],
    "c62": [663, 9], "c61": [663, 11], "c47": [663, 2], "c31": [663, 12],
    "c55": [663, 4], "c59": [663, 6],
    "c63": [692, 6], "k0": [684, 6],
}

TPL = {
    'FileModelVersion': {'Major': 1, 'Minor': 0},
    'Name': 'example',
    'Version': 5,
    'SavedTotalBlockCount': 47,
    'SavedMaterialCost': 495.0,
    'ContainedMaterialCost': 0.0,
    'ItemDictionary': {
        '683': '19945f75-8353-45e1-938f-a548fa05e05e',
        '694': 'ebb394e6-0a4e-4b44-8244-7480fc6adedf',
        '693': '52c8ef4e-c524-4a87-b112-4e0cdf1290c1',
        '666': 'e83a407f-f7e7-489d-a4b4-fb09d514fe2d',
        '663': 'beeb99bb-349c-4a1f-9d53-25a21c065596',
        '692': '64109192-fd8e-422b-a9e8-74295d3d74ea',
        '684': '2ae437c8-afe6-4d6d-9562-0423227878b2',
        '437': 'e63040c9-0027-4fd3-be30-67fe3e950140',
    },
    'Blueprint': {
        'ContainedMaterialCost': 0.0,
        'CSI': [0.0, 0.0, -1.0, 0.0, -1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0,
                0.0, 1.0, 3.0, -1.0, -1.0, 0.0, -1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 18.800001, 0.0,
                0.1, 0.1, 1.0, 1.0, 3.0, -1.0, 0.0, -1.0, 0.0, -1.0, 1.0, 0.0, -1.0, 0.0, 0.0, -1.0,
                0.0, -1.0, 0.0, 0.0, -1.0, 47.0, 0.0, -1.0, 0.0, 0.0, 500.0, -1.0, 13.0, 0.0, 0.0, 0.0,
                17.676767, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, -1.0, -1.0,
                -1.0, 756.250305, 0.0, 63.333332, 0.0, -1.0, -1.0, -1.0, -1.0, -1.0, -1.0, -1.0, -1.0,
                -1.0, -1.0, -1.0, -1.0, -1.0, 0.0, -1.0],
        'COL': ['0.01176471,0,0,0', '1,0,0,0.5', '0,1,0,0.5', '0,0,1,0.5', '0.1,0.1,0.1,0.5',
                '0.3,0.3,0.3,0.5', '0.5,0.5,0.5,0.5', '1,1,1,0.1', '1,1,1,0.5', '1,1,1,0.99',
                '1,0.9215686,0.01568628,0.99', '0,1,1,0.99', '1,0,1,0.99',
                '0.5408734,0.8455245,0.9787545,0.3657378', '0.06499729,0.5737704,0.4179692,0.1798419',
                '0.04512747,0.5814766,0.5379955,0.6396661', '0.3979633,0.0519582,0.06064571,0.2511657',
                '0.5531747,0.5425049,0.9252644,0.8878701', '0.5919824,0.05671757,0.1736044,0.2787442',
                '0.2403846,0.5534183,0.9153219,0.1821972', '0.4697966,0.2476291,0.3036404,0.119322',
                '0.6459292,0.1236056,0.3558439,0.343811', '0.08735508,0.4336842,0.7298032,0.2987832',
                '0.3218038,0.3052403,0.9156698,0.0710172', '0.1661632,0.5122464,0.5078668,0.4908085',
                '0.9594334,0.9640367,0.06962984,0.3558548', '0.4378442,0.9825489,0.1220277,0.4788301',
                '0,0,0,0', '0,0,0,0', '0,0,0,0', '0,0,0,0', '0,0,0,0'],
        'SCs': [],
        'DesignFrame': None,
        'SettingsStillBefore': None,
        'SaveNotes': None,
        'CarriedShells': None,
        'BLP': ['0,1,-1', '0,1,-2', '0,1,-3', '0,1,-4', '0,1,-5', '0,1,-6', '0,1,-7', '0,1,-8',
                '0,1,-9', '0,1,-10', '0,1,-11', '0,1,-12', '0,1,-13', '0,1,-14', '0,1,-15', '0,1,-16',
                '0,1,-17', '0,1,-18', '0,1,-19', '0,1,-20', '0,1,-21', '0,1,-22', '0,1,-23', '0,1,-24',
                '0,1,-25', '0,1,-26', '0,1,-27', '0,1,-28', '0,1,-29', '0,1,-30', '0,1,-31', '0,1,-32',
                '0,1,-33', '0,1,-34', '0,1,-35', '0,1,-36', '0,1,-37', '0,1,-38', '0,1,-39', '0,1,-40',
                '0,1,-41', '0,1,-42', '0,1,-43', '0,1,-44', '0,1,-45', '0,1,-46', '0,1,-47'],
        'BLR': [11, 7, 16, 19, 13, 15, 12, 14, 21, 22, 10, 6, 13, 7, 9, 3, 18, 20, 23, 17, 10, 8, 0, 4,
                4, 10, 14, 12, 23, 20, 17, 18, 3, 13, 7, 9, 3, 21, 19, 9, 11, 2, 12, 4, 6, 6, 6],
        'BP1': None,
        'BP2': None,
        'BCI': [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        'BEI': None,
        'BlockData': '',
        'VehicleData': '8FsKAQAAAAAOAAAAAAAPJwAAAAAA0AcAAAAAAJ9xBAAAAAAADgAAAAAADycAAAAAAKCGAQAAAABXLgAAAAAAAAcAAAAAAAAAAAAAAABHKQEAAAAAABUAAAAAAAAAAAAAAABzJwAAAAAAZAAAAAAAAD41FAAAAAAABwAAACMAAQAAAAAAAAoABM3MzD0LAATNzMw9DAAEzczMPQ0ABM3MzD0OAATNzMw9UkMAAAAAAAAHAAAAAAABAAAAAAAAwX1WnwAAAAAHAAAABwAAAAAAAAAAAAAEAQAAAMRKAAAAAAAABwAAAAAAAAAAAAAAADntBwAAAAAABwAAAAcAAQAAAAAAAAAABDdLhzy3dNkAAAAAACMAAABNAOlIAQAAAADoSAEAAAAAMW4WAAAAADBuFgAAGgAybhYAABoAAAAQAAAAAAAAAAAAAAAAAAAAAAEABDJuFgAAAAxfU0hBUkVEX0NBTV8CAAwAAAAAAACAPwAAwMEFAAQsAAAACAAEAQAAAAkABAEAAAAr3goAAAAAAAcAAAAIAAEAAAAAAAAAAAEBAQABAVmgAAAAAAAAAAAAAAAA0KtlAAAAAAAOAAAABwAAAAAAAAAAAQAAAAAHABEABAEAAADCJ2EAAAAAAAcAAABGAAAAAAAAAAAAAAQAAEhCCgAEAADIwQ8ABAAAXEIUAAQAAPpDGQAEAIA7RTIABABAHEY3AAQAQBxGHgAEAACAPyMABAAAgD8oAAQAAKBBMo5QAAAAAAAHAAAAAAAAAAAAAAAALssEAAAAAAAHAAAAAAAkiAAAAAAAEugBAAAAAAAOAAAAAAAPJwAAAAAAoIYBAAAAAKH5VgAAAAAAHAAAAAAADycAAAAAAKBjbwAAAABB6nAAAAAAQOpwAAAAAA==',
        'designChanged': False,
        'blueprintVersion': 5,
        'blueprintName': 'example',
        'SerialisedInfo': {'JsonDictionary': {}, 'IsEmpty': True},
        'Name': None,
        'ItemNumber': 437,
        'LocalPosition': '-42113.35,86.99311,-42362.78',
        'LocalRotation': '0,-0.05342521,0,0.9985719',
        'ForceId': 1926671496,
        'TotalBlockCount': 47,
        'MaxCords': '0,1,-1',
        'MinCords': '0,1,-47',
        'BlockIds': [683, 683, 683, 683, 683, 683, 683, 683, 683, 683, 683, 683, 694, 694, 694, 694,
                     694, 694, 694, 694, 694, 694, 694, 694, 693, 693, 693, 693, 693, 693, 693, 693,
                     693, 693, 693, 693, 666, 666, 666, 663, 663, 663, 663, 663, 663, 692, 684],
        'BlockState': '=0,47',
        'AliveCount': 47,
        'BlockStringData': [],
        'BlockStringDataIds': [],
        'GameVersion': '4.4.4.2',
        'PersistentSubObjectIndex': 0,
        'PersistentBlockIndex': 0,
        'AuthorDetails': {
            'Valid': False,
            'ForeignBlocks': 0,
            'CreatorId': '00000000-0000-0000-0000-000000000000',
            'ObjectId': '00000000-0000-0000-0000-000000000000',
            'CreatorReadableName': '',
            'HashV1': '',
        },
        'BlockCount': 47,
    },
}

HI = [2, 3, 1, 0, 4, 5]

# Export-space correction: rotate the horizontal footprint 90 degrees
# counter-clockwise while keeping the vertical axis unchanged.
EXPORT_ROT_CCW = [3, 2, 0, 1, 4, 5]


def _add_boosters():
    face = {c: 1 << i for i, c in enumerate('RLBFUD')}
    groups = (
        (538, 'RBFU RBFD LBFU LBFD RFUD RBUD LFUD LBUD RLFU RLBU RLFD RLBD',
         [11, 7, 15, 5, 18, 19, 23, 17, 12, 14, 6, 4]),
        (542, 'LRU LRD LRF LRB UDR UDL UDF UDB FBR FBL FBU FBD',
         [14, 2, 10, 8, 19, 17, 23, 20, 7, 5, 13, 3]),
        (539, 'LR UD FB', [3, 10, 0]),
        (537, 'RLBFUD', [0]),
    )
    for block_id, shapes, codes in groups:
        for shape, code in zip(shapes.split(), codes):
            CODES['u' + str(sum(face[c] for c in shape))] = [block_id, code]
    TPL['ItemDictionary'].update({
        '537': '9a3f63f4-48b6-4fe0-9f59-9fac3d073750',
        '538': '645a71be-2a80-4228-b036-9de863576708',
        '539': 'dae50de2-b76f-4b24-b33e-f713621a3410',
        '542': 'a3edc805-8355-4fb3-8d94-d5c19d1a86d9',
    })


_add_boosters()


def remap_face_mask(mask: int, direction_map) -> int:
    """Remap the six direction bits through a direction-index permutation."""
    result = 0
    for old_direction, new_direction in enumerate(direction_map):
        result |= ((mask >> old_direction) & 1) << new_direction
    return result


PK = {"7": 21, "11": 22, "19": 10, "35": 6, "13": 19, "14": 16,
      "28": 11, "44": 7, "49": 14, "50": 12, "52": 15, "56": 13}

DIRS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
OPP = [1, 0, 3, 2, 5, 4]
AR = ['→', '←', '↓', '↑', '▲', '▼']
CNT = [m.bit_count() for m in range(64)]

SYS = []
for a in (3, 12, 48):
    for d in range(6):
        if not (a >> d & 1):
            SYS.append(63 ^ (a | (1 << d)))

BEST = [-1] * 4096
for c in range(64):
    for k in range(64):
        top = -1
        for r, mask in enumerate(SYS):
            if mask & c and CNT[k & ~mask] > top:
                top = CNT[k & ~mask]
                BEST[c * 64 + k] = r


def _pairs(mask: int) -> int:
    return sum(1 for p in (3, 12, 48) if (mask & p) == p)


SHAPES = [m for m in range(64)
          if CNT[m] > 4
          or (CNT[m] == 4 and _pairs(m) == 2)
          or (CNT[m] == 3 and _pairs(m) == 1)
          or (CNT[m] == 2 and _pairs(m) == 0)]
SHAPES.sort(key=lambda m: CNT[m])

PICK = [-1] * 4096
for r in range(64):
    for b in range(64):
        for m in SHAPES:
            if (m & r) == r and not (m & b):
                PICK[r * 64 + b] = m
                break


def _id(x, y, X, Y):
    return x, y


def _fx(x, y, X, Y):
    return X - 1 - x, y


def _fy(x, y, X, Y):
    return x, Y - 1 - y


def _r2(x, y, X, Y):
    return X - 1 - x, Y - 1 - y


def _r1(x, y, X, Y):
    return X - 1 - y, x


def _r3(x, y, X, Y):
    return y, Y - 1 - x


ID = (_id, [0, 1, 2, 3, 4, 5])
FX = (_fx, [1, 0, 2, 3, 4, 5])
FY = (_fy, [0, 1, 3, 2, 4, 5])
R2 = (_r2, [1, 0, 3, 2, 4, 5])
R1 = (_r1, [2, 3, 1, 0, 4, 5])
R3 = (_r3, [3, 2, 0, 1, 4, 5])

TRANSFORMS = {0: [ID], 1: [ID, FX], 2: [ID, FY], 3: [ID, FX, FY, R2],
              4: [ID, R2], 5: [ID, R1, R2, R3]}

SYM_MAP = {'None': 0, 'Mirror X': 1, 'Mirror Y': 2, 'Mirror X + Y': 3,
           'Rotate 180°': 4, 'Rotate 90°': 5}

SHAPE_PRESETS = ['Box', 'Cylinder', 'Cone', 'Pyramid', 'Sphere', 'Diamond', 'Cross', 'Tube']


def _editor_transforms(sym, X, Y):
    """Coordinate/direction transforms with X and Y bound, for the editors."""
    ident = (lambda x, y: (x, y), (0, 1, 2, 3, 4, 5))
    fx = (lambda x, y: (X - 1 - x, y), (1, 0, 2, 3, 4, 5))
    fy = (lambda x, y: (x, Y - 1 - y), (0, 1, 3, 2, 4, 5))
    r2 = (lambda x, y: (X - 1 - x, Y - 1 - y), (1, 0, 3, 2, 4, 5))
    r1 = (lambda x, y: (X - 1 - y, x), (2, 3, 1, 0, 4, 5))
    r3 = (lambda x, y: (y, Y - 1 - x), (3, 2, 0, 1, 4, 5))
    return [[ident], [ident, fx], [ident, fy], [ident, fx, fy, r2],
            [ident, r2], [ident, r1, r2, r3]][sym]


def _preset_bytes(name, X, Y, Z):
    """A ready-made block set used as starting material for the shape editor."""
    cx, cy, cz = (X - 1) / 2, (Y - 1) / 2, (Z - 1) / 2
    m = bytearray(X * Y * Z)
    for z in range(Z):
        for y in range(Y):
            for x in range(X):
                nx = (x - cx) / (X / 2)
                ny = (y - cy) / (Y / 2)
                nz = (z - cz) / (Z / 2)
                if name == 'Cylinder':
                    ok = nx * nx + ny * ny <= 1
                elif name == 'Cone':
                    f = 1 - 0.9 * (z / (Z - 1) if Z > 1 else 0)
                    ok = nx * nx + ny * ny <= f * f
                elif name == 'Pyramid':
                    f = 1 - 0.92 * (z / (Z - 1) if Z > 1 else 0)
                    ok = max(abs(nx), abs(ny)) <= f
                elif name == 'Sphere':
                    ok = nx * nx + ny * ny + nz * nz <= 1
                elif name == 'Diamond':
                    ok = abs(nx) + abs(ny) + abs(nz) <= 1.05
                elif name == 'Cross':
                    ok = (abs(x - cx) <= max(0.5, (X - 1) / 6)
                          or abs(y - cy) <= max(0.5, (Y - 1) / 6))
                elif name == 'Tube':
                    d = math.hypot(nx, ny)
                    ok = 0.42 <= d <= 1
                else:
                    ok = True
                if ok:
                    m[x + X * (y + Y * z)] = 1
    return bytes(m)


def _section_after_transform(symmetry: int, sections: int, transform_index: int, label: int) -> int:
    """Use exactly the same symmetry-to-section mapping as the search engine."""
    transform_count = len(TRANSFORMS[symmetry])
    if sections == 1:
        return 0
    if transform_count == 4 and sections % 4 == 0:
        tail = ((label % 4 + transform_index) % 4 if symmetry == 5
                else ((label % 4) ^ transform_index))
        return label - label % 4 + tail
    return label ^ (transform_index & 1)


BESTB = None


def build_bestb():
    """The hard-separation orientation lookup, built once on first use."""
    global BESTB
    if BESTB is not None:
        return
    table = [-1] * 262144
    for c in range(1, 64):
        base_c = c * 4096
        for k in range(64):
            base = base_c + k * 64
            for bad in range(64):
                if bad & ~k:
                    continue
                top = -1
                for r, mask in enumerate(SYS):
                    if (mask & c) and (mask & bad) == bad:
                        value = CNT[k & ~mask]
                        if value > top:
                            top = value
                            table[base + bad] = r
    BESTB = table


def random_index(k: int) -> int:
    return random.randrange(k)


def shuffle_indices(values):
    values = list(values)
    for i in range(len(values) - 1, 0, -1):
        j = random_index(i + 1)
        values[i], values[j] = values[j], values[i]
    return values


# ---------------------------------------------------------------------------
# Themes: dark by default, light available from the toolbar.
# ---------------------------------------------------------------------------
UI_FONT = 'Segoe UI'

DARK = {
    'bg': '#0a101d', 'bg2': '#0c1424', 'surface': '#121c30', 'panel': '#17253f',
    'field': '#0e1728', 'border': '#26385a', 'border_hi': '#3a5382',
    'text': '#e9effb', 'muted': '#93a7c9', 'faint': '#5c7196',
    'accent': '#ffb347', 'accent_hi': '#ffc46b', 'accent_press': '#e69a2e',
    'accent_ink': '#201409', 'accent_off': '#4a3a20', 'accent_off_ink': '#8a7a5c',
    'cyan': '#41c7f4', 'green': '#57d98f', 'red': '#ff6b6b',
    'magenta': '#f26ae0', 'amber': '#ffd166',
    'thumb': '#31486e', 'thumb_hi': '#4a6a9e',
    'canvas': '#0c1424', 'cell_empty': '#101b30', 'cell_line': '#233450',
    'title': '#dbe7ff', 'ink': '#111111',
    'packer': '#c9c2b4', 'packer_line': '#8d8676',
    'comp': '#6fbf85', 'comp_line': '#3f7d52',
    'boost': '#f0a04b', 'boost_line': '#a5641f', 'con_line': '#5c7196',
    'header_a': '#0d1b36', 'header_b': '#14324a', 'header_grid': '#1b2e4e',
    'header_title': '#ecf3ff', 'header_sub': '#8fb0d8',
    'danger_bg': '#3a1a22', 'danger_line': '#5c2a34', 'danger_hi': '#4a222c',
    'ok_bg': '#123524', 'ok_line': '#1f5c3a', 'ok_hi': '#1a4a31',
    'sect': ['#41c7f4', '#ff6b6b', '#c084fc', '#ffb347',
             '#57d98f', '#ffd166', '#8fa3ff', '#f26ae0'],
}

LIGHT = {
    'bg': '#f0f2f5', 'bg2': '#e7ebf0', 'surface': '#ffffff', 'panel': '#e2e8f0',
    'field': '#ffffff', 'border': '#b6bfcc', 'border_hi': '#cdd6e2',
    'text': '#16202e', 'muted': '#4e5c70', 'faint': '#8794a6',
    'accent': '#e08a1e', 'accent_hi': '#f0a03a', 'accent_press': '#c9761a',
    'accent_ink': '#1a1206', 'accent_off': '#e6d5b8', 'accent_off_ink': '#8a7a5c',
    'cyan': '#1f7fa8', 'green': '#2e7d4f', 'red': '#c0392b',
    'magenta': '#a4269c', 'amber': '#b8860b',
    'thumb': '#c3ccd8', 'thumb_hi': '#a9b6c8',
    'canvas': '#f3f3f3', 'cell_empty': '#f3f3f3', 'cell_line': '#999999',
    'title': '#222222', 'ink': '#111111',
    'packer': '#cfc9bd', 'packer_line': '#888888',
    'comp': '#7cc48a', 'comp_line': '#5c9e69',
    'boost': '#f0a04b', 'boost_line': '#a5641f', 'con_line': '#777777',
    'header_a': '#dfe6ef', 'header_b': '#eef3f8', 'header_grid': '#d2dae4',
    'header_title': '#16202e', 'header_sub': '#4e5c70',
    'danger_bg': '#f7dcd9', 'danger_line': '#e0b4ae', 'danger_hi': '#f0cdc8',
    'ok_bg': '#d9f0e0', 'ok_line': '#a9d8b8', 'ok_hi': '#c8e8d2',
    'sect': ['#54a9c7', '#d96f75', '#a47bc6', '#d28e45',
             '#7cc48a', '#c9b847', '#8f9bd9', '#d884bd'],
}

PAL = dict(DARK)


def _mix(c1: str, c2: str, t: float) -> str:
    a = tuple(int(c1[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(c2[i:i + 2], 16) for i in (1, 3, 5))
    return '#%02x%02x%02x' % tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _dark_titlebar(window, dark=True):
    """Best-effort dark native title bar on Windows 10/11; skipped elsewhere."""
    if platform.system() != 'Windows':
        return
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        value = ctypes.c_int(1 if dark else 0)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(value), ctypes.sizeof(value))
    except Exception:
        pass


def _apply_theme(root, mode='dark'):
    """(Re)apply the whole ttk theme; safe to call again when switching modes."""
    PAL.clear()
    PAL.update(DARK if mode == 'dark' else LIGHT)

    for name, size, weight in (('TkDefaultFont', 10, 'normal'), ('TkTextFont', 10, 'normal'),
                               ('TkMenuFont', 10, 'normal'), ('TkHeadingFont', 11, 'bold')):
        try:
            tkfont.nametofont(name).configure(family=UI_FONT, size=size, weight=weight)
        except tk.TclError:
            pass

    root.configure(bg=PAL['bg'])
    try:
        root.tk_setPalette(background=PAL['bg'], foreground=PAL['text'],
                           activeBackground=PAL['panel'], activeForeground=PAL['text'],
                           selectBackground=PAL['accent'], selectForeground=PAL['accent_ink'],
                           highlightBackground=PAL['border'], insertBackground=PAL['text'],
                           troughColor=PAL['field'])
    except tk.TclError:
        pass

    style = ttk.Style(root)
    try:
        style.theme_use('clam')
    except tk.TclError:
        pass

    style.configure('.', background=PAL['bg'], foreground=PAL['text'],
                    fieldbackground=PAL['field'], bordercolor=PAL['border'],
                    lightcolor=PAL['surface'], darkcolor=PAL['bg'],
                    troughcolor=PAL['field'], focuscolor=PAL['border_hi'],
                    insertcolor=PAL['text'], selectbackground=PAL['accent'],
                    selectforeground=PAL['accent_ink'], relief='flat', borderwidth=0)
    style.map('.', foreground=[('disabled', PAL['faint'])])

    style.configure('TFrame', background=PAL['bg'])
    style.configure('TLabel', background=PAL['bg'], foreground=PAL['text'])
    style.configure('Muted.TLabel', background=PAL['bg'], foreground=PAL['muted'])
    style.configure('Hint.TLabel', background=PAL['bg'], foreground=PAL['faint'], font=(UI_FONT, 8))
    style.configure('Stat.TLabel', background=PAL['bg'], foreground=PAL['cyan'])
    style.configure('Warn.TLabel', background=PAL['bg'], foreground=PAL['amber'])

    style.configure('TLabelframe', background=PAL['bg'], bordercolor=PAL['border'],
                    relief='solid', borderwidth=1)
    style.configure('TLabelframe.Label', background=PAL['bg'], foreground=PAL['accent'],
                    font=(UI_FONT, 10, 'bold'))

    style.configure('TButton', background=PAL['panel'], foreground=PAL['text'],
                    bordercolor=PAL['border'], focusthickness=0, padding=(12, 7),
                    relief='flat', font=(UI_FONT, 10))
    style.map('TButton',
              background=[('pressed', PAL['thumb']), ('active', PAL['border_hi']),
                          ('disabled', PAL['surface'])],
              foreground=[('disabled', PAL['faint'])],
              bordercolor=[('active', PAL['border_hi'])])

    style.configure('Accent.TButton', background=PAL['accent'], foreground=PAL['accent_ink'],
                    bordercolor=PAL['accent'], font=(UI_FONT, 10, 'bold'), padding=(16, 8))
    style.map('Accent.TButton',
              background=[('pressed', PAL['accent_press']), ('active', PAL['accent_hi']),
                          ('disabled', PAL['accent_off'])],
              foreground=[('disabled', PAL['accent_off_ink'])])

    style.configure('Danger.TButton', background=PAL['danger_bg'], foreground=PAL['red'],
                    bordercolor=PAL['danger_line'])
    style.map('Danger.TButton',
              background=[('pressed', PAL['danger_line']), ('active', PAL['danger_hi']),
                          ('disabled', PAL['surface'])],
              foreground=[('disabled', PAL['faint'])])

    style.configure('Success.TButton', background=PAL['ok_bg'], foreground=PAL['green'],
                    bordercolor=PAL['ok_line'])
    style.map('Success.TButton',
              background=[('pressed', PAL['ok_line']), ('active', PAL['ok_hi']),
                          ('disabled', PAL['surface'])],
              foreground=[('disabled', PAL['faint'])])

    style.configure('Ghost.TButton', background=PAL['surface'], foreground=PAL['cyan'],
                    bordercolor=PAL['border'])
    style.map('Ghost.TButton',
              background=[('pressed', PAL['thumb']), ('active', PAL['panel']),
                          ('disabled', PAL['surface'])],
              foreground=[('disabled', PAL['faint'])])

    style.configure('Tool.TButton', background=PAL['panel'], foreground=PAL['text'],
                    bordercolor=PAL['border'], padding=(8, 5), font=(UI_FONT, 9))
    style.map('Tool.TButton',
              background=[('pressed', PAL['thumb']), ('active', PAL['border_hi']),
                          ('disabled', PAL['surface'])],
              foreground=[('disabled', PAL['faint'])])

    style.configure('ToolOn.TButton', background=PAL['accent'], foreground=PAL['accent_ink'],
                    bordercolor=PAL['accent'], padding=(8, 5), font=(UI_FONT, 9, 'bold'))
    style.map('ToolOn.TButton',
              background=[('pressed', PAL['accent_press']), ('active', PAL['accent_hi'])])

    style.configure('TEntry', fieldbackground=PAL['field'], foreground=PAL['text'],
                    insertcolor=PAL['text'], bordercolor=PAL['border'],
                    lightcolor=PAL['field'], darkcolor=PAL['field'], padding=5,
                    selectbackground=PAL['accent'], selectforeground=PAL['accent_ink'])
    style.map('TEntry', fieldbackground=[('disabled', PAL['surface'])],
              bordercolor=[('focus', PAL['cyan'])])

    style.configure('TCombobox', fieldbackground=PAL['field'], background=PAL['panel'],
                    foreground=PAL['text'], arrowcolor=PAL['text'],
                    bordercolor=PAL['border'], lightcolor=PAL['field'],
                    darkcolor=PAL['field'], padding=4,
                    selectbackground=PAL['field'], selectforeground=PAL['text'])
    style.map('TCombobox',
              fieldbackground=[('readonly', PAL['field']), ('disabled', PAL['surface'])],
              foreground=[('readonly', PAL['text']), ('disabled', PAL['faint'])],
              arrowcolor=[('active', PAL['accent']), ('disabled', PAL['faint'])],
              bordercolor=[('focus', PAL['cyan'])])
    root.option_add('*TCombobox*Listbox.background', PAL['surface'])
    root.option_add('*TCombobox*Listbox.foreground', PAL['text'])
    root.option_add('*TCombobox*Listbox.selectBackground', PAL['accent'])
    root.option_add('*TCombobox*Listbox.selectForeground', PAL['accent_ink'])
    root.option_add('*TCombobox*Listbox.borderWidth', 0)
    root.option_add('*TCombobox*Listbox.highlightThickness', 0)

    style.configure('TCheckbutton', background=PAL['bg'], foreground=PAL['text'],
                    indicatorcolor=PAL['field'], indicatorrelief='flat',
                    indicatormargin=4, bordercolor=PAL['border'], focusthickness=0, padding=4)
    style.map('TCheckbutton',
              background=[('active', PAL['bg']), ('disabled', PAL['bg'])],
              foreground=[('disabled', PAL['faint'])],
              indicatorcolor=[('selected', PAL['accent']), ('disabled', PAL['surface']),
                              ('!selected', PAL['field'])])

    style.configure('TScale', troughcolor=PAL['field'], background=PAL['thumb'],
                    bordercolor=PAL['border'], lightcolor=PAL['thumb'],
                    darkcolor=PAL['thumb'], relief='flat', borderwidth=1)
    style.map('TScale', background=[('active', PAL['thumb_hi']), ('pressed', PAL['accent'])])

    style.configure('Horizontal.TProgressbar', troughcolor=PAL['field'],
                    background=PAL['accent'], bordercolor=PAL['field'],
                    lightcolor=PAL['accent_hi'], darkcolor=PAL['accent'], thickness=10)

    for orient in ('Vertical.TScrollbar', 'Horizontal.TScrollbar'):
        style.configure(orient, troughcolor=PAL['bg2'], background=PAL['thumb'],
                        bordercolor=PAL['bg2'], arrowcolor=PAL['muted'],
                        lightcolor=PAL['thumb'], darkcolor=PAL['thumb'],
                        relief='flat', gripcount=0, arrowsize=12)
        style.map(orient, background=[('pressed', PAL['accent']), ('active', PAL['thumb_hi'])],
                  arrowcolor=[('active', PAL['text'])])

    style.configure('TSeparator', background=PAL['border'])
    return style


class CRAMEngine:
    """Faithful Python translation of the original search and wiring logic."""

    def __init__(self, config):
        self.X = config['X']
        self.Y = config['Y']
        self.Z = config['Z']
        self.S = config['S']
        self.tol = config['tol']
        self.iters = config['iters']
        self.sym = config['sym']
        self.center = config['center']
        self.hard = self.S > 1 and config['hard']
        self.area_size = config['area']
        self.round_shape = config['round']
        self.shape_blocks = list(config.get('shape') or [])
        self.n = self.X * self.Y * self.Z
        self.AREA = self.area_size > 0
        self.LOCK = self.S == 1 and self.center
        self.skip_until = 0
        self.it = 0
        self.cur = 0.0
        self.best = {'p': 0, 'w': None}
        self.cancelled = False
        self.compM = [0] * 4
        self._setup()

    def _setup(self):
        X, Y, Z, S = self.X, self.Y, self.Z, self.S
        N = self.area_size

        if self.sym == 5 and X != Y:
            raise ValueError('Rotation 90° requires X = Y.')
        if not isinstance(S, int) or S < 1:
            raise ValueError('Sections must be a whole number, 1 or more.')
        if self.sym and S > 1 and S % 2:
            raise ValueError('With symmetry, the number of sections must be 1 or even.')

        self.T = TRANSFORMS[self.sym]
        self.ROT = []
        self.DP = []
        for _coord, direction_map in self.T:
            row = []
            for mask in SYS:
                rotated = 0
                for d, to in enumerate(direction_map):
                    rotated |= ((mask >> d) & 1) << to
                row.append(SYS.index(rotated) if rotated in SYS else -1)
            self.ROT.append(row)
            self.DP.append(direction_map)

        self.LAB = []
        for k in range(len(self.T)):
            labels = []
            for label in range(S):
                if S == 1:
                    value = 0
                elif len(self.T) == 4 and S % 4 == 0:
                    tail = ((label % 4 + k) % 4 if self.sym == 5
                            else ((label % 4) ^ k))
                    value = label - label % 4 + tail
                else:
                    value = label ^ (k & 1)
                labels.append(value)
            self.LAB.append(labels)

        if not isinstance(N, int) or N < 0 or N > min(X, Y):
            raise ValueError('Outlet area size must be a whole number from 0 to min(X, Y).')
        if N and self.sym and ((X - N) % 2 or (Y - N) % 2):
            raise ValueError('With symmetry the outlet area must be exactly centered: X−N and Y−N must be even.')

        def inside(x, y):
            if not self.round_shape:
                return True
            return (((x - (X - 1) / 2) / (X / 2)) ** 2
                    + ((y - (Y - 1) / 2) / (Y / 2)) ** 2 <= 1)

        blocks = self.shape_blocks
        if blocks and len(blocks) != self.n:
            raise ValueError('The editor shape does not match X×Y×Z.')

        def exists(i):
            if blocks:
                return bool(blocks[i])
            return inside(i % X, (i // X) % Y)

        if blocks:
            if not any(blocks):
                raise ValueError('The editor shape is empty. Place at least one block.')
            for z in range(Z):
                for y in range(Y):
                    for x in range(X):
                        if not blocks[x + X * (y + Y * z)]:
                            continue
                        for transform, _dm in self.T:
                            u, v = transform(x, y, X, Y)
                            if not blocks[u + X * (v + Y * z)]:
                                raise ValueError('The editor shape must be symmetric for the selected symmetry mode.')

        self.nb = [-1] * (self.n * 6)
        self.g = [-1] * self.n
        self.orbits = []
        seen = [False] * self.n

        for z in range(Z):
            for y in range(Y):
                for x in range(X):
                    i = x + X * (y + Y * z)
                    if not exists(i):
                        continue
                    for d, (dx, dy, dz) in enumerate(DIRS):
                        u, v, w = x + dx, y + dy, z + dz
                        if 0 <= u < X and 0 <= v < Y and 0 <= w < Z:
                            j = u + X * (v + Y * w)
                            if exists(j):
                                self.nb[i * 6 + d] = j
                    if seen[i]:
                        continue
                    orbit = {'cells': [], 'ks': [], 'allowed': list(range(len(SYS))), 'noCon': False}
                    for k, (transform, _direction_map) in enumerate(self.T):
                        u, v = transform(x, y, X, Y)
                        j = u + X * (v + Y * z)
                        if j == i:
                            orbit['allowed'] = [r for r in orbit['allowed']
                                                if self.ROT[k][r] == r]
                            if any(label != s for s, label in enumerate(self.LAB[k])):
                                orbit['noCon'] = True
                        if not seen[j]:
                            seen[j] = True
                            orbit['cells'].append(j)
                            orbit['ks'].append(k)
                    self.orbits.append(orbit)

        self.areaM = [0] * self.n
        self.orbitOf = [-1] * self.n
        area_cells = 0
        for j, orbit in enumerate(self.orbits):
            for i in orbit['cells']:
                self.orbitOf[i] = j

        if self.AREA:
            y0 = (Y - N) >> 1
            x0 = (X - N) >> 1
            for y in range(y0, y0 + N):
                for x in range(x0, x0 + N):
                    i = x + X * (y + Y * (Z - 1))
                    oi = self.orbitOf[i]
                    if oi >= 0 and i in self.orbits[oi]['cells']:
                        self.areaM[i] = 1
                        area_cells += 1
            if area_cells < S:
                raise ValueError(f'The {N}×{N} area has only {area_cells} cells, but there are {S} sections. Increase the area.')

        top_count = sum(len(o['cells']) for o in self.orbits
                        if o['cells'][0] >= X * Y * (Z - 1))
        if S > top_count:
            raise ValueError('There cannot be more sections than cells in the top layer.')

        def mid(a, length):
            return a == ((length - 1) // 2) or a == (length // 2)

        self.orbits_cm = [0] * self.n
        for orbit in self.orbits:
            orbit['lock'] = bool(self.LOCK and any(
                i >= X * Y * (Z - 1)
                and mid(i % X, X)
                and mid((i // X) % Y, Y)
                for i in orbit['cells']))
        if self.LOCK:
            for orbit in self.orbits:
                if orbit['lock']:
                    for i in orbit['cells']:
                        self.orbits_cm[i] = 1

        self.st = [0] * len(self.orbits)
        self.live = [0] * self.n
        self.conM = [0] * (4 * S)
        self.touched = []
        self.owner = [-1] * self.n
        self.stamp = [0] * self.n
        self.tmp = [0] * self.n
        self.ver = 0
        if self.hard:
            build_bestb()
        self.comp = [-1] * self.n
        self.queue = [0] * self.n
        self.choice = [-1] * len(self.orbits)
        self.sec = [0] * len(self.orbits)
        self.pts = [0] * S

        for j, orbit in enumerate(self.orbits):
            r = random.random()
            label = min(S - 1, ((orbit['cells'][0] % (X * Y)) * S) // (X * Y))
            self.put(j, 2 + label if r < .2 else 1 if r < .65 else 0)

        if self.AREA:
            candidates = shuffle_indices(
                j for j, orbit in enumerate(self.orbits)
                if not orbit['noCon'] and any(self.areaM[i] for i in orbit['cells']))
            covered = set()
            for j in candidates:
                if len(covered) >= S:
                    break
                orbit = self.orbits[j]
                label = -1
                for candidate in range(S):
                    if all(self.LAB[k][candidate] not in covered for k in orbit['ks']):
                        label = candidate
                        break
                if label < 0:
                    continue
                for k in orbit['ks']:
                    covered.add(self.LAB[k][label])
                xy = orbit['cells'][0] % (X * Y)
                for z in range(Z):
                    self.put(self.orbitOf[xy + z * X * Y], 2 + label)

        self.evaluate()
        self.cur = self.score()['s']
        self.it = 0
        self.best = {'p': 0, 'w': None}

    def put(self, j, value):
        orbit = self.orbits[j]
        if orbit['lock']:
            value = 2
        if orbit['noCon'] and value:
            value = 0
        self.st[j] = value
        for a, cell in enumerate(orbit['cells']):
            self.g[cell] = 2 + self.LAB[orbit['ks'][a]][value - 2] if value > 1 else value

    def masks(self, orbit):
        for touched in self.touched:
            self.conM[touched] = 0
        self.touched.clear()
        for a, cell in enumerate(orbit['cells']):
            mask = 0
            for d in range(6):
                neighbor = self.nb[cell * 6 + d]
                if neighbor < 0:
                    continue
                if self.g[neighbor] == 0:
                    mask |= 1 << d
                elif self.live[neighbor]:
                    index = a * self.S + self.live[neighbor] - 1
                    if not self.conM[index]:
                        self.touched.append(index)
                    self.conM[index] |= 1 << d
            self.compM[a] = mask

    def gain(self, orbit, section, orientation):
        total = 0
        for a in range(len(orbit['cells'])):
            k = orbit['ks'][a]
            rotated_index = self.ROT[k][orientation]
            if rotated_index < 0:
                return -1
            mask = SYS[rotated_index]
            if not (self.conM[a * self.S + self.LAB[k][section]] & mask):
                return -1
            total += CNT[self.compM[a] & ~mask]
        return total

    def add(self, orbit, section, orientation, sign):
        for a in range(len(orbit['cells'])):
            k = orbit['ks'][a]
            rotated_index = self.ROT[k][orientation]
            if rotated_index < 0:
                continue
            self.pts[self.LAB[k][section]] += sign * CNT[self.compM[a] & ~SYS[rotated_index]]

    def hard_gain(self, orbit, section, orientation, commit):
        self.ver += 1
        total = 0
        for a, cell in enumerate(orbit['cells']):
            k = orbit['ks'][a]
            section_id = self.LAB[k][section]
            rotated_index = self.ROT[k][orientation]
            if rotated_index < 0:
                return -1
            mask = SYS[rotated_index]
            if not (self.conM[a * self.S + section_id] & mask):
                return -1
            pack_mask = self.compM[a] & ~mask
            for d in range(6):
                if pack_mask >> d & 1:
                    neighbor = self.nb[cell * 6 + d]
                    if commit:
                        self.owner[neighbor] = section_id
                        continue
                    if self.owner[neighbor] >= 0 and self.owner[neighbor] != section_id:
                        return -1
                    if self.stamp[neighbor] == self.ver and self.tmp[neighbor] != section_id:
                        return -1
                    self.stamp[neighbor] = self.ver
                    self.tmp[neighbor] = section_id
            total += CNT[pack_mask]
        return total

    def owned_by(self, orbit, section, orientation):
        for a, cell in enumerate(orbit['cells']):
            k = orbit['ks'][a]
            section_id = self.LAB[k][section]
            rotated_index = self.ROT[k][orientation]
            if rotated_index < 0:
                return False
            pack_mask = self.compM[a] & ~SYS[rotated_index]
            for d in range(6):
                if pack_mask >> d & 1:
                    neighbor = self.nb[cell * 6 + d]
                    if self.owner[neighbor] != section_id:
                        return False
        return True

    def evaluate(self):
        self.comp[:] = [-1] * self.n
        self.nets = [None] * self.S
        top_start = self.X * self.Y * (self.Z - 1)

        for i in range(self.n):
            value = self.g[i]
            if value < 2 or self.comp[i] >= 0:
                continue
            length = 1
            root = -1
            has_center = not self.LOCK
            self.queue[0] = i
            self.comp[i] = i
            head = 0
            while head < length:
                cell = self.queue[head]
                head += 1
                if root < 0 and cell >= top_start and (not self.AREA or self.areaM[cell]):
                    root = cell
                if not has_center and self.orbits_cm[cell]:
                    has_center = True
                for d in range(6):
                    neighbor = self.nb[cell * 6 + d]
                    if neighbor >= 0 and self.comp[neighbor] < 0 and self.g[neighbor] == value:
                        self.comp[neighbor] = i
                        self.queue[length] = neighbor
                        length += 1
            if root >= 0 and has_center:
                slot = value - 2
                if self.nets[slot] is None or length > self.nets[slot]['len']:
                    self.nets[slot] = {'root': root, 'len': length, 'id': i}

        for i in range(self.n):
            value = self.g[i]
            self.live[i] = (value - 1 if value > 1 and self.nets[value - 2] is not None
                            and self.nets[value - 2]['id'] == self.comp[i] else 0)

        self.pts[:] = [0] * self.S
        if self.hard:
            self.owner[:] = [-1] * self.n

        for j, orbit in enumerate(self.orbits):
            self.choice[j] = -1
            if self.st[j] != 1:
                continue
            self.masks(orbit)
            top = 0
            pick = -1
            picked_section = 0
            all_orientations = len(orbit['allowed']) == 12
            one_cell = all_orientations and len(orbit['cells']) == 1

            sections = []
            for d in range(6):
                neighbor = self.nb[orbit['cells'][0] * 6 + d]
                if neighbor >= 0 and self.live[neighbor]:
                    label = self.live[neighbor] - 1
                    if label not in sections:
                        sections.append(label)

            for section in sections:
                if self.hard:
                    if one_cell:
                        bad = 0
                        for d in range(6):
                            if self.compM[0] >> d & 1:
                                neighbor = self.nb[orbit['cells'][0] * 6 + d]
                                owner = self.owner[neighbor]
                                if owner >= 0 and owner != section:
                                    bad |= 1 << d
                        if BESTB is None:
                            build_bestb()
                        r = BESTB[(self.conM[section] * 64 + self.compM[0]) * 64 + bad]
                        if r < 0:
                            continue
                        value = CNT[self.compM[0] & ~SYS[r]]
                        if value > top or (value == top and pick >= 0 and self.pts[section] < self.pts[picked_section]):
                            top, pick, picked_section = value, r, section
                    else:
                        for r in orbit['allowed']:
                            value = self.hard_gain(orbit, section, r, False)
                            if value >= 0 and (value > top or (value == top and pick >= 0 and self.pts[section] < self.pts[picked_section])):
                                top, pick, picked_section = value, r, section
                    continue

                candidates = [BEST[self.conM[section] * 64 + self.compM[0]]] if all_orientations else orbit['allowed']
                for r in candidates:
                    if r < 0:
                        continue
                    value = (CNT[self.compM[0] & ~SYS[r]] if one_cell
                             else self.gain(orbit, section, r))
                    if value > top or (value == top and pick >= 0 and self.pts[section] < self.pts[picked_section]):
                        top, pick, picked_section = value, r, section

            if pick >= 0:
                self.choice[j] = pick
                self.sec[j] = picked_section
                self.add(orbit, picked_section, pick, 1)
                if self.hard:
                    self.hard_gain(orbit, picked_section, pick, True)

    def score(self):
        lowest = min(self.pts)
        capped = 0
        total = 0
        for points in self.pts:
            capped += min(points, lowest + self.tol)
            total += points
        return {'c': capped, 'lo': lowest, 's': capped + .001 * total}

    def trim(self):
        while True:
            highest = max(self.pts)
            if highest - min(self.pts) <= self.tol:
                return
            rich = self.pts.index(highest)
            chosen_j = -1
            chosen_r = -1
            least_reduction = 1e9
            for j, orientation0 in enumerate(self.choice):
                if orientation0 < 0:
                    continue
                orbit = self.orbits[j]
                self.masks(orbit)
                for orientation in [-1] + orbit['allowed']:
                    if orientation >= 0 and (self.gain(orbit, self.sec[j], orientation) < 0
                                             or (self.hard and not self.owned_by(orbit, self.sec[j], orientation))):
                        continue
                    self.add(orbit, self.sec[j], orientation0, -1)
                    if orientation >= 0:
                        self.add(orbit, self.sec[j], orientation, 1)
                    reduction = highest - self.pts[rich]
                    if orientation >= 0:
                        self.add(orbit, self.sec[j], orientation, -1)
                    self.add(orbit, self.sec[j], orientation0, 1)
                    if reduction > 0 and reduction < least_reduction:
                        least_reduction = reduction
                        chosen_j = j
                        chosen_r = orientation
            if chosen_j < 0:
                return
            orbit = self.orbits[chosen_j]
            self.masks(orbit)
            self.add(orbit, self.sec[chosen_j], self.choice[chosen_j], -1)
            if chosen_r >= 0:
                self.add(orbit, self.sec[chosen_j], chosen_r, 1)
            self.choice[chosen_j] = chosen_r

    def wire(self):
        n = self.n
        type_map = [0] * n
        ori = [0] * n
        face = [0] * n
        req = [0] * n
        blk = [0] * n
        own = [0] * n
        keep = self.live.copy()
        service = []

        for j, orbit in enumerate(self.orbits):
            if self.choice[j] < 0:
                continue
            for a, cell in enumerate(orbit['cells']):
                k = orbit['ks'][a]
                r = self.ROT[k][self.choice[j]]
                if r < 0:
                    return None
                type_map[cell] = 1
                ori[cell] = r
                service.append((cell, self.LAB[k][self.sec[j]] + 1, SYS[r]))
                for d in range(6):
                    neighbor = self.nb[cell * 6 + d]
                    if neighbor >= 0 and not (SYS[r] >> d & 1) and self.g[neighbor] == 0:
                        type_map[neighbor] = 3

        def tree(section_label):
            root = -1
            total = 0
            top_start = self.X * self.Y * (self.Z - 1)
            for i in range(n):
                if keep[i] == section_label:
                    total += 1
                    if root < 0 and i >= top_start and (not self.AREA or self.areaM[i]):
                        root = i
            q = [] if root < 0 else [root]
            from_dir = {-1: -1} if root < 0 else {root: -1}
            head = 0
            while head < len(q):
                cell = q[head]
                head += 1
                for d in range(6):
                    neighbor = self.nb[cell * 6 + d]
                    if neighbor >= 0 and keep[neighbor] == section_label and neighbor not in from_dir:
                        from_dir[neighbor] = OPP[d]
                        q.append(neighbor)
            return {'q': q, 'from': from_dir} if len(q) == total else None

        def ok(section_label):
            for cell, section_id, mask in service:
                if section_id != section_label:
                    continue
                connected_to_compactor = False
                for d in range(6):
                    neighbor = self.nb[cell * 6 + d]
                    if (mask >> d & 1) and neighbor >= 0 and keep[neighbor] == section_label:
                        connected_to_compactor = True
                        break
                if not connected_to_compactor:
                    return False
            return tree(section_label) is not None

        for orbit in self.orbits:
            if orbit['lock']:
                continue
            old = [keep[cell] for cell in orbit['cells']]
            if not any(old):
                continue
            for cell in orbit['cells']:
                keep[cell] = 0
            if not all(not label or ok(label) for label in old):
                for a, cell in enumerate(orbit['cells']):
                    keep[cell] = old[a]

        top_start = self.X * self.Y * (self.Z - 1)
        up_direction = 4
        for label in range(1, self.S + 1):
            result = tree(label)
            if result is None or not result['q']:
                return None
            outlet_root = result['q'][0]
            if outlet_root < top_start:
                return None
            req[outlet_root] |= 1 << up_direction
            for cell in result['q']:
                d = result['from'][cell]
                if d >= 0:
                    req[cell] |= 1 << d
                    req[self.nb[cell * 6 + d]] |= 1 << OPP[d]

        for cell, section_id, mask in service:
            for d in range(6):
                neighbor = self.nb[cell * 6 + d]
                if (mask >> d & 1) and neighbor >= 0 and keep[neighbor]:
                    target = req if keep[neighbor] == section_id else blk
                    target[neighbor] |= 1 << OPP[d]

        for cell in range(n):
            if keep[cell]:
                for d in range(6):
                    neighbor = self.nb[cell * 6 + d]
                    if neighbor >= 0 and keep[neighbor] and keep[neighbor] != keep[cell]:
                        blk[cell] |= 1 << d

        for orbit in self.orbits:
            if not keep[orbit['cells'][0]]:
                continue
            required = 0
            blocked = 0
            for a, cell in enumerate(orbit['cells']):
                for d, to in enumerate(self.DP[orbit['ks'][a]]):
                    required |= ((req[cell] >> to) & 1) << d
                    blocked |= ((blk[cell] >> to) & 1) << d
            shape = PICK[required * 64 + blocked] if self.S > 1 else 63
            if shape < 0:
                return None
            for a, cell in enumerate(orbit['cells']):
                type_map[cell] = 2
                own[cell] = keep[cell] - 1
                mapped_face = 0
                for d, to in enumerate(self.DP[orbit['ks'][a]]):
                    mapped_face |= ((shape >> d) & 1) << to
                face[cell] = mapped_face

        has_up = [False] * self.S
        for cell in range(top_start, n):
            if (type_map[cell] == 2 and 0 <= own[cell] < self.S
                    and (face[cell] & (1 << up_direction))):
                has_up[own[cell]] = True
        if not all(has_up):
            return None

        return {'type': type_map, 'ori': ori, 'face': face, 'own': own}

    def try_record(self, score, force=False):
        if (score['c'] <= self.best['p']
                or (self.S > 1 and score['lo'] == 0)
                or (not force and self.it < self.skip_until)):
            return
        if self.S > 1:
            self.trim()
        total = sum(self.pts)
        wiring = None
        if total > self.best['p'] and min(self.pts) > 0:
            wiring = self.wire()
        if wiring:
            self.best = {'p': total, 'w': wiring, 'pts': self.pts.copy()}
        else:
            self.skip_until = self.it + 25

    def search(self, count=500, stop_event=None):
        end = min(self.iters, self.it + count)
        N = len(self.orbits)
        while self.it < end:
            if stop_event is not None and stop_event.is_set():
                break
            temperature = math.pow(.15, self.it / self.iters)
            j = random_index(N)
            h = random_index(N)
            a = self.st[j]
            b = self.st[h]
            if random.random() < .5:
                self.put(j, b)
                self.put(h, a)
            else:
                k = random_index(3)
                neighbor = self.nb[self.orbits[j]['cells'][0] * 6 + random_index(6)]
                value = (k if k < 2 else
                         2 + (self.g[neighbor] - 2 if neighbor >= 0 and self.g[neighbor] > 1
                              and random.random() < .8 else random_index(self.S)))
                self.put(j, value)
            if self.st[j] == a and self.st[h] == b:
                self.it += 1
                continue
            self.evaluate()
            current_score = self.score()
            self.try_record(current_score, False)
            if (current_score['s'] >= self.cur
                    or random.random() < math.exp((current_score['s'] - self.cur) / temperature)):
                self.cur = current_score['s']
            else:
                self.put(j, a)
                self.put(h, b)
            self.it += 1
        if self.it >= self.iters:
            self.evaluate()
            self.try_record(self.score(), True)

    def export_layout(self):
        if not self.best['w']:
            raise ValueError('Find a valid layout first.')
        wiring = self.best['w']
        result = []
        for i, block_type in enumerate(wiring['type']):
            if not block_type:
                continue
            x = i % self.X
            y = (i // self.X) % self.Y
            z = i // (self.X * self.Y)
            if block_type == 1:
                block_code = self.get_code('p', 63 ^ SYS[wiring['ori'][i]])
            elif block_type == 2:
                block_code = self.get_code('c', wiring['face'][i])
            elif block_type == 4:
                block_code = self.get_code('u', wiring['face'][i])
            else:
                block_code = CODES['k0']
            result.append([x, y, z, block_code])
        return result

    @staticmethod
    def get_code(kind, face_mask):
        if kind == 'p':
            mapped = remap_face_mask(face_mask, EXPORT_ROT_CCW)
            rotation = PK.get(str(mapped))
            if rotation is None:
                raise ValueError(f'No packer rotation found for export mask {mapped}.')
            return [683, rotation]
        mapped = remap_face_mask(face_mask, HI)
        mapped = remap_face_mask(mapped, EXPORT_ROT_CCW)
        pair = CODES.get(kind + str(mapped))
        if pair is None:
            raise ValueError(f'No block code found for shape {kind}{mapped} in the block table.')
        return pair

    def make_blueprint(self, name):
        cells = self.export_layout()
        bp = copy.deepcopy(TPL)
        blueprint = bp['Blueprint']
        xyz = [[x, z + 1, -y] for x, y, z, _code in cells]
        count = len(cells)
        ext_min = [min(p[a] for p in xyz) for a in range(3)]
        ext_max = [max(p[a] for p in xyz) for a in range(3)]
        blueprint.update({
            'BlockIds': [cell[3][0] for cell in cells],
            'BLP': [','.join(map(str, p)) for p in xyz],
            'BLR': [cell[3][1] for cell in cells],
            'BCI': [0] * count,
            'BlockState': f'=0,{count}',
            'AliveCount': count,
            'BlockCount': count,
            'TotalBlockCount': count,
            'MinCords': ','.join(map(str, ext_min)),
            'MaxCords': ','.join(map(str, ext_max)),
            'blueprintName': name,
        })
        bp['Name'] = name
        bp['SavedTotalBlockCount'] = count
        return bp


# ---------------------------------------------------------------------------
# Native C++ engine loader and adapter
# ---------------------------------------------------------------------------
_NATIVE_LIB = None
_DLL_DIRECTORY_HANDLES = []


def _prepare_windows_dll_search(folder, compiler=None):
    """Register MSYS2 runtime folders for dependent DLL lookup on Python 3.8+."""
    if platform.system() != 'Windows' or not hasattr(os, 'add_dll_directory'):
        return []
    candidates = [Path(folder)]
    if compiler:
        try:
            candidates.append(Path(compiler).resolve().parent)
        except OSError:
            pass
    for entry in os.environ.get('PATH', '').split(os.pathsep):
        entry = entry.strip().strip('"')
        if entry and any(tag in entry.lower() for tag in ('msys', 'mingw', 'ucrt')):
            candidates.append(Path(entry))
    candidates.extend((
        Path(r'C:\msys64\ucrt64\bin'),
        Path(r'C:\msys64\mingw64\bin'),
    ))
    added = []
    seen = set()
    for directory in candidates:
        try:
            key = str(directory.resolve()).casefold()
            if key in seen or not directory.is_dir():
                continue
            seen.add(key)
            handle = os.add_dll_directory(str(directory.resolve()))
            _DLL_DIRECTORY_HANDLES.append(handle)
            added.append(str(directory.resolve()))
        except (OSError, AttributeError):
            continue
    return added


def _find_cpp_compiler():
    compiler = (shutil.which('g++') or shutil.which('clang++') or shutil.which('c++'))
    if compiler or platform.system() != 'Windows':
        return compiler
    for candidate in (r'C:\msys64\ucrt64\bin\g++.exe',
                      r'C:\msys64\mingw64\bin\g++.exe'):
        if Path(candidate).is_file():
            return candidate
    return None


def _load_native_core():
    """Build the optimized C++ engine once, then load it with ctypes."""
    global _NATIVE_LIB
    if _NATIVE_LIB is not None:
        return _NATIVE_LIB

    frozen = getattr(sys, 'frozen', False)
    folder = Path(sys._MEIPASS) if frozen else Path(__file__).resolve().parent
    source = folder / 'cram_core.cpp'
    if not frozen and not source.exists():
        raise RuntimeError('cram_core.cpp was not found. Place it next to cram_generator.py.')

    system = platform.system()
    if system == 'Windows':
        library_path = folder / 'cram_core_v5.dll'
    elif system == 'Darwin':
        library_path = folder / 'libcram_core_v5.dylib'
    else:
        library_path = folder / 'libcram_core_v5.so'

    needs_build = not frozen and (not library_path.exists()
                                  or library_path.stat().st_mtime < source.stat().st_mtime)
    compiler = _find_cpp_compiler()
    if system == 'Windows':
        _prepare_windows_dll_search(folder, compiler)

    if needs_build:
        if compiler is None:
            raise RuntimeError(
                'C++ compiler g++ was not found. Install the following package in MSYS2 UCRT64: '
                'mingw-w64-ucrt-x86_64-gcc, then run run_windows.bat. '
                'The compiler is usually located in C:\\msys64\\ucrt64\\bin.'
            )
        if system == 'Windows':
            command = [compiler, '-O3', '-DNDEBUG', '-std=c++17', '-shared',
                       '-static-libgcc', '-static-libstdc++',
                       '-o', str(library_path), str(source)]
        elif system == 'Darwin':
            command = [compiler, '-O3', '-DNDEBUG',
                       '-std=c++17', '-dynamiclib', '-fPIC',
                       '-o', str(library_path), str(source)]
        else:
            command = [compiler, '-O3', '-DNDEBUG',
                       '-std=c++17', '-shared', '-fPIC',
                       '-o', str(library_path), str(source)]
        try:
            result = subprocess.run(command, cwd=folder, capture_output=True,
                                    text=True, check=False)
        except OSError as exc:
            raise RuntimeError(f'Could not start the C++ compiler: {exc}') from exc
        if result.returncode != 0:
            details = (result.stderr or result.stdout or 'unknown error')[-5000:]
            raise RuntimeError('Failed to build the C++ engine:\n' + details)

    if system == 'Windows':
        _prepare_windows_dll_search(folder, compiler)
    try:
        lib = ctypes.CDLL(str(library_path))
    except OSError as exc:
        if system == 'Windows':
            raise RuntimeError(
                'Windows found cram_core_v5.dll but could not load one of its dependencies. '
                'The MSYS2 UCRT64 folder must be available: C:\\msys64\\ucrt64\\bin. '
                'Make sure it contains g++.exe and the runtime DLLs, then run '
                'run_windows.bat from the generator folder. '
                f'Windows details: {exc}'
            ) from exc
        raise RuntimeError(f'Could not load the C++ engine: {exc}') from exc

    lib.cram_create.restype = ctypes.c_void_p
    lib.cram_create.argtypes = ([ctypes.c_int] * 11
                                + [ctypes.POINTER(ctypes.c_int), ctypes.c_int,
                                   ctypes.POINTER(ctypes.c_int),
                                   ctypes.c_char_p, ctypes.c_int])
    lib.cram_create_ex.restype = ctypes.c_void_p
    lib.cram_create_ex.argtypes = ([ctypes.c_int] * 11
                                   + [ctypes.POINTER(ctypes.c_int), ctypes.c_int,
                                      ctypes.POINTER(ctypes.c_int),
                                      ctypes.POINTER(ctypes.c_int), ctypes.c_int,
                                      ctypes.c_char_p, ctypes.c_int])
    lib.cram_set_equal.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.cram_free.argtypes = [ctypes.c_void_p]
    lib.cram_step.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.cram_step.restype = ctypes.c_int
    lib.cram_get_it.argtypes = [ctypes.c_void_p]
    lib.cram_get_it.restype = ctypes.c_int
    lib.cram_get_best_p.argtypes = [ctypes.c_void_p]
    lib.cram_get_best_p.restype = ctypes.c_int
    lib.cram_result_json.argtypes = [ctypes.c_void_p]
    lib.cram_result_json.restype = ctypes.c_char_p

    _NATIVE_LIB = lib
    return lib


class NativeCRAMEngine(CRAMEngine):
    """Same UI/export interface as CRAMEngine, with the search in native C++."""

    def __init__(self, config):
        self.X = config['X']
        self.Y = config['Y']
        self.Z = config['Z']
        self.S = config['S']
        self.tol = config['tol']
        self.iters = config['iters']
        self.sym = config['sym']
        self.center = config['center']
        self.hard = self.S > 1 and config['hard']
        self.area_size = config['area']
        self.round_shape = config['round']
        self.outlet_pattern = list(config.get('outlet_pattern') or [])
        self.shape_blocks = list(config.get('shape') or [])
        self.n = self.X * self.Y * self.Z
        self.AREA = self.area_size > 0
        self.it = 0
        self.best = {'p': 0, 'w': None}
        self.g = []
        self.areaM = []
        self.nb = []
        self._lib = _load_native_core()
        self._handle = None
        self._collected = False

        error_buffer = ctypes.create_string_buffer(1024)
        args = [self.X, self.Y, self.Z, self.S, self.tol, self.iters,
                self.sym, int(self.center), int(self.hard), self.area_size,
                int(self.round_shape)]

        self._pattern_array = ((ctypes.c_int * len(self.outlet_pattern))(*self.outlet_pattern)
                               if self.outlet_pattern else None)
        pattern_ptr = (ctypes.cast(self._pattern_array, ctypes.POINTER(ctypes.c_int))
                       if self._pattern_array is not None else None)

        self._shape_array = ((ctypes.c_int * len(self.shape_blocks))(*self.shape_blocks)
                             if self.shape_blocks else None)
        shape_ptr = (ctypes.cast(self._shape_array, ctypes.POINTER(ctypes.c_int))
                     if self._shape_array is not None else None)

        self.boosters = list(config.get('boosters') or [0] * self.S)
        booster_array = (ctypes.c_int * len(self.boosters))(*self.boosters)

        self._handle = self._lib.cram_create_ex(
            *args, pattern_ptr, len(self.outlet_pattern), booster_array,
            shape_ptr, len(self.shape_blocks), error_buffer, len(error_buffer)
        )
        if not self._handle:
            raise ValueError(error_buffer.value.decode('utf-8', errors='replace'))

        self.equal = bool(config.get('equal')) and self.hard
        self.compactor_counts = []
        if self.equal:
            self._lib.cram_set_equal(self._handle, 1)

    def search(self, count=500, stop_event=None):
        if self._handle is None or (stop_event is not None and stop_event.is_set()):
            return
        self.it = self._lib.cram_step(self._handle, int(count))
        self.best['p'] = self._lib.cram_get_best_p(self._handle)

    def collect_result(self):
        if self._collected or self._handle is None:
            return
        raw = self._lib.cram_result_json(self._handle)
        data = json.loads(raw.decode('utf-8'))
        self.it = data['it']
        wiring = None
        if data['has_best']:
            wiring = {'type': data['type'], 'ori': data['ori'],
                      'face': data['face'], 'own': data['own']}
        self.best = {'p': data['best_p'], 'w': wiring, 'pts': data['pts']}
        self.g = data['g']
        self.areaM = data['areaM']
        self.compactor_counts = data.get('cc', [])
        self.shapeM = data.get('shapeM', [1] * self.n)
        self.outletM = data.get('outletM', [0] * self.n)
        self.nb = data['nb']
        self._collected = True
        self._lib.cram_free(self._handle)
        self._handle = None

    def close(self):
        if self._handle is not None:
            self._lib.cram_free(self._handle)
            self._handle = None

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass
# ---------------------------------------------------------------------------
# Tkinter interface
# ---------------------------------------------------------------------------
class CRAMApp:
    def __init__(self, root):
        self.root = root
        self.root.title('CRAM Generator')
        self.root.geometry('1250x950')
        self.root.minsize(940, 700)
        self.theme_mode = 'dark'
        self.style = _apply_theme(root, self.theme_mode)
        _dark_titlebar(root, True)
        self.events = queue.Queue()
        self.stop_event = None
        self.worker = None
        self.engine = None
        self.running = False
        self.outlet_pattern_config = None
        self.shape_config = None      # {'key': (X, Y, Z), 'blocks': bytes}
        self._build_ui()
        self._poll_events()

    # -- header -------------------------------------------------------------
    def _build_header(self, outer):
        self.header = tk.Canvas(outer, height=72, background=PAL['bg2'], highlightthickness=0)
        self.header.pack(fill='x', pady=(0, 10))
        self.header.bind('<Configure>', self._draw_header)

    def _draw_header(self, _event=None):
        c = self.header
        w = max(c.winfo_width(), 420)
        h = 72
        c.configure(background=PAL['bg2'])
        c.delete('all')
        steps = 56
        for i in range(steps):
            t = i / (steps - 1)
            col = _mix(PAL['header_a'], PAL['header_b'], t)
            c.create_rectangle(w * i / steps, 0, w * (i + 1) / steps + 1, h, fill=col, outline='')
        for gx in range(0, w, 26):
            c.create_line(gx, 0, gx, h, fill=PAL['header_grid'])
        for gy in range(0, h, 26):
            c.create_line(0, gy, w, gy, fill=PAL['header_grid'])
        c.create_rectangle(0, h - 3, w, h, fill=PAL['accent'], outline='')
        c.create_text(16, h // 2, anchor='w', text='CRAM Generator',
                      font=(UI_FONT, 17, 'bold'), fill=PAL['header_title'])

    def toggle_theme(self):
        self.theme_mode = 'light' if self.theme_mode == 'dark' else 'dark'
        self.style = _apply_theme(self.root, self.theme_mode)
        _dark_titlebar(self.root, self.theme_mode == 'dark')
        self.theme_btn.configure(text='☀ Light theme' if self.theme_mode == 'dark' else '🌙 Dark theme')
        self.canvas.configure(background=PAL['canvas'])
        self._draw_header()
        if self.engine and self.engine.best['w']:
            self._render_result(self.engine)

    # -- main UI ------------------------------------------------------------
    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=10)
        outer.pack(fill='both', expand=True)
        self._build_header(outer)

        params = ttk.LabelFrame(outer, text='Generation Settings', padding=8)
        params.pack(fill='x')
        self.vars = {}

        def add_entry(key, label, default, width=9, row=0, col=0):
            frame = ttk.Frame(params)
            frame.grid(row=row, column=col, padx=5, pady=4, sticky='w')
            ttk.Label(frame, text=label).pack(anchor='w')
            var = tk.StringVar(value=str(default))
            ttk.Entry(frame, textvariable=var, width=width).pack(anchor='w')
            self.vars[key] = var

        def add_combo(key, label, values, default, row=0, col=0, width=18):
            frame = ttk.Frame(params)
            frame.grid(row=row, column=col, padx=5, pady=4, sticky='w')
            ttk.Label(frame, text=label).pack(anchor='w')
            var = tk.StringVar(value=default)
            widget = ttk.Combobox(frame, textvariable=var, values=values,
                                  state='readonly', width=width)
            widget.pack(anchor='w')
            self.vars[key] = var
            return widget

        add_entry('X', 'X', 7, row=0, col=0)
        add_entry('Y', 'Y', 7, row=0, col=1)
        add_entry('Z', 'Z (layers)', 5, row=0, col=2)

        shape_box = add_combo('shape', 'Shape', ['Square', 'Circle', 'Custom'],
                              'Square', row=0, col=3, width=14)
        self.shape_edit_btn = ttk.Button(shape_box.master, text='Shape editor…',
                                         command=self.edit_shape, style='Ghost.TButton')
        self.shape_edit_btn.pack(anchor='w', pady=(5, 0))
        self.shape_import_btn = ttk.Button(shape_box.master, text='Import .blueprint…',
                                           command=self.import_blueprint_shape, style='Ghost.TButton')
        self.shape_import_btn.pack(anchor='w', pady=(4, 0))
        ttk.Label(shape_box.master, text='Shape import accepts aluminium blocks only.',
                  style='Warn.TLabel', wraplength=160).pack(anchor='w', pady=(3, 0))
        self.shape_summary_var = tk.StringVar()
        ttk.Label(shape_box.master, textvariable=self.shape_summary_var,
                  style='Hint.TLabel', wraplength=160).pack(anchor='w', pady=(3, 0))

        add_combo('sym', 'Symmetry', [
            'None', 'Mirror X', 'Mirror Y', 'Mirror X + Y',
            'Rotate 180°', 'Rotate 90°'], 'None', row=0, col=4, width=18)

        add_entry('S', 'Sections', 1, row=1, col=0)
        add_entry('tol', 'Max difference between sections', 0, row=1, col=1)
        add_entry('iters', 'Iterations', 1000000, width=13, row=1, col=3)
        add_entry('gauge', 'Gauge per section, mm (1600 or 2000,1500)', 1000, width=24, row=3, col=0)

        options = ttk.Frame(params)
        options.grid(row=1, column=4, padx=5, pady=4, sticky='nw')
        self.hard_var = tk.BooleanVar(value=False)
        self.center_var = tk.BooleanVar(value=False)
        self.hard_check = ttk.Checkbutton(options, text='Hard separation between sections',
                                          variable=self.hard_var)
        self.hard_check.pack(anchor='w')
        self.equal_var = tk.BooleanVar(value=False)
        self.equal_check = ttk.Checkbutton(options,
                                           text='Equal compactor count per section (needs hard separation)',
                                           variable=self.equal_var)
        self.equal_check.pack(anchor='w')
        self.hard_var.trace_add('write', lambda *_: self._update_option_states())
        self.center_check = ttk.Checkbutton(options,
                                            text='Connector in the center of the top layer (1 section)',
                                            variable=self.center_var)
        self.center_check.pack(anchor='w')

        pattern_options = ttk.Frame(params)
        pattern_options.grid(row=2, column=0, columnspan=5, padx=5, pady=(8, 2), sticky='w')
        self.pattern_enabled_var = tk.BooleanVar(value=False)
        self.pattern_check = ttk.Checkbutton(
            pattern_options, text='Use outlet pattern (every marked face is a mandatory outlet)',
            variable=self.pattern_enabled_var)
        self.pattern_check.pack(side='left')
        self.pattern_edit_btn = ttk.Button(pattern_options, text='Edit outlets…',
                                           command=self.edit_outlet_pattern, style='Ghost.TButton')
        self.pattern_edit_btn.pack(side='left', padx=(8, 8))
        self.pattern_summary_var = tk.StringVar(
            value='No custom outlets: each section exits upward through the top face.')
        ttk.Label(pattern_options, textvariable=self.pattern_summary_var,
                  style='Muted.TLabel').pack(side='left')

        self.vars['S'].trace_add('write', lambda *_: self._update_option_states())
        for key in ('X', 'Y', 'Z', 'shape', 'sym'):
            self.vars[key].trace_add('write', lambda *_: self._update_option_states())
        self._update_option_states()

        controls = ttk.Frame(outer)
        controls.pack(fill='x', pady=8)
        self.find_btn = ttk.Button(controls, text='Find', command=self.start_search,
                                   style='Accent.TButton')
        self.find_btn.pack(side='left')
        self.stop_btn = ttk.Button(controls, text='Stop', command=self.stop_search,
                                   state='disabled', style='Danger.TButton')
        self.stop_btn.pack(side='left', padx=(6, 0))
        self.export_btn = ttk.Button(controls, text='Export .blueprint', command=self.export_blueprint,
                                     state='disabled', style='Success.TButton')
        self.export_btn.pack(side='left', padx=(6, 12))
        self.theme_btn = ttk.Button(controls, text='☀ Light theme', command=self.toggle_theme,
                                    style='Ghost.TButton')
        self.theme_btn.pack(side='right')
        self.status_var = tk.StringVar(value='Ready to search.')
        ttk.Label(controls, textvariable=self.status_var,
                  style='Muted.TLabel').pack(side='left', fill='x', expand=True)

        self.progress = ttk.Progressbar(outer, mode='determinate', maximum=100)
        self.progress.pack(fill='x', pady=(0, 8))

        self.result_label = ttk.Label(outer, text='The result will appear here after the search.',
                                      wraplength=1100, style='Muted.TLabel')
        self.result_label.pack(anchor='w', pady=(0, 6))

        view = ttk.LabelFrame(outer, text='Layers', padding=4)
        view.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(view, background=PAL['canvas'], highlightthickness=0)
        self.h_scroll = ttk.Scrollbar(view, orient='horizontal', command=self.canvas.xview)
        self.v_scroll = ttk.Scrollbar(view, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=self.h_scroll.set, yscrollcommand=self.v_scroll.set)
        self.canvas.grid(row=0, column=0, sticky='nsew')
        self.v_scroll.grid(row=0, column=1, sticky='ns')
        self.h_scroll.grid(row=1, column=0, sticky='ew')
        view.rowconfigure(0, weight=1)
        view.columnconfigure(0, weight=1)

    def _update_option_states(self):
        try:
            one = int(self.vars['S'].get()) == 1
        except ValueError:
            one = False
        self.center_check.configure(state='normal' if one else 'disabled')
        self.hard_check.configure(state='disabled' if one else 'normal')
        self.equal_check.configure(state='normal' if not one and self.hard_var.get() else 'disabled')

        key = self._shape_key()
        if self.vars['shape'].get() == 'Custom':
            if self.shape_config and key and self.shape_config['key'] == key:
                self.shape_summary_var.set(f'Editor shape: {sum(self.shape_config["blocks"]):,} blocks')
            else:
                self.shape_summary_var.set('No shape built for this size — open the editor.')
        else:
            self.shape_summary_var.set('Preset footprint. Pick Custom to build your own.')

        meta = self.outlet_pattern_config
        if not meta:
            self.pattern_summary_var.set('No custom outlets: each section exits upward through the top face.')
        elif meta['key'] != self._pattern_key():
            self.pattern_summary_var.set('Saved outlets do not match the current size / shape / sections.')
        else:
            values = list(meta['marks'].values())
            self.pattern_summary_var.set('Outlets: ' + ', '.join(
                f'S{i + 1}: {values.count(i + 1)}' for i in range(meta['key'][3])))

    # -- shape helpers ------------------------------------------------------
    def _shape_key(self):
        try:
            return tuple(int(self.vars[k].get()) for k in ('X', 'Y', 'Z'))
        except (ValueError, KeyError):
            return None

    def _exists_bytes(self):
        """Which cells exist for the current settings (editor shape or preset)."""
        key = self._shape_key()
        if not key or min(key) < 1:
            return None
        X, Y, Z = key
        mode = self.vars['shape'].get()
        if mode == 'Custom':
            cfg = self.shape_config
            if cfg and cfg['key'] == key:
                return cfg['blocks']
            return bytes(X * Y * Z)
        if mode == 'Circle':
            return _preset_bytes('Cylinder', X, Y, Z)
        return b'\x01' * (X * Y * Z)

    def _shape_digest(self):
        data = self._exists_bytes()
        return hashlib.sha1(data).hexdigest()[:10] if data else ''

    def _pattern_key(self):
        try:
            return (tuple(int(self.vars[k].get()) for k in ('X', 'Y', 'Z', 'S'))
                    + (self.vars['shape'].get(), self._shape_digest()))
        except (ValueError, KeyError):
            return None

    def import_blueprint_shape(self):
        """Import a From the Depths .blueprint and use its blocks as the volume."""
        if self.running:
            return
        if open_blueprint_import is None:
            messagebox.showerror('Import', 'cram_blueprint.py is missing. Place it next to cram_generator.py.')
            return
        key = self._shape_key()
        if not key or min(key) < 2:
            messagebox.showerror('Import', 'Enter valid X, Y and Z (greater than 1) first.')
            return
        try:
            sections = max(1, int(self.vars['S'].get()))
        except ValueError:
            sections = 1

        result = open_blueprint_import(self.root, key, sections,
                                       SYM_MAP[self.vars['sym'].get()], PAL, UI_FONT)
        if not result:
            return
        X, Y, Z = result['key']
        if result['resize']:
            for name, value in zip(('X', 'Y', 'Z'), (X, Y, Z)):
                self.vars[name].set(str(value))
        self.shape_config = {'key': (X, Y, Z), 'blocks': result['blocks']}
        self.vars['shape'].set('Custom')
        self._update_option_states()
        self.status_var.set(f'Imported "{result["name"]}": {sum(result["blocks"]):,} blocks → {X}×{Y}×{Z}.')

    # -- SHAPE EDITOR -------------------------------------------------------
    def edit_shape(self):
        """Build the volume block by block in three projections."""
        if self.running:
            return
        key = self._shape_key()
        if not key or min(key) < 2:
            messagebox.showerror('Shape editor', 'Enter valid X, Y and Z (greater than 1) first.')
            return
        X, Y, Z = key
        try:
            S = max(1, int(self.vars['S'].get()))
        except ValueError:
            S = 1
        sym = SYM_MAP[self.vars['sym'].get()]
        if sym == 5 and X != Y:
            messagebox.showerror('Shape editor', 'Rotation 90° requires X = Y.')
            return

        transforms = _editor_transforms(sym, X, Y)
        n = X * Y * Z
        saved = self.shape_config
        if saved and saved['key'] == key:
            blocks = bytearray(saved['blocks'])
        elif self.vars['shape'].get() == 'Circle':
            blocks = bytearray(_preset_bytes('Cylinder', X, Y, Z))
        else:
            blocks = bytearray(b'\x01' * n)

        dlg = tk.Toplevel(self.root)
        dlg.title('Shape editor — build the volume block by block')
        dlg.configure(bg=PAL['bg'])
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.geometry('1120x820')
        dlg.minsize(980, 680)
        _dark_titlebar(dlg, self.theme_mode == 'dark')

        state = {'view': 'Top (X–Y)', 'slice': 0, 'tool': 'place',
                 'undo': [], 'redo': [], 'drag': False, 'erase': False}
        cap = 64 if n <= 60000 else 16

        ttk.Label(dlg, text=f'Every painted cell is one block of the CRAM volume ({X}×{Y}×{Z}). '
                            'Left mouse places blocks, right mouse removes them, drag to stroke. '
                            'Switch projection to build sideways or vertically.',
                  style='Muted.TLabel', wraplength=1080).pack(anchor='w', padx=10, pady=(10, 4))

        body = ttk.Frame(dlg)
        body.pack(fill='both', expand=True, padx=10, pady=(0, 6))
        tools = ttk.Frame(body, width=258)
        tools.pack(side='left', fill='y', padx=(0, 10))
        tools.pack_propagate(False)
        right = ttk.Frame(body)
        right.pack(side='left', fill='both', expand=True)

        def idx(x, y, z):
            return x + X * (y + Y * z)

        def view_spec():
            v = state['view']
            if v == 'Top (X–Y)':
                return X, Y, Z, 'Layer Z'
            if v == 'Front (X–Z)':
                return X, Z, Y, 'Row Y'
            return Y, Z, X, 'Column X'

        def to_xyz(c, r, s):
            v = state['view']
            if v == 'Top (X–Y)':
                return c, r, s
            if v == 'Front (X–Z)':
                return c, s, Z - 1 - r
            return s, c, Z - 1 - r

        def from_xyz(x, y, z):
            v = state['view']
            s = state['slice']
            if v == 'Top (X–Y)':
                return (x, y) if z == s else None
            if v == 'Front (X–Z)':
                return (x, Z - 1 - z) if y == s else None
            return (y, Z - 1 - z) if x == s else None

        # brush
        brush_frame = ttk.LabelFrame(tools, text='Brush', padding=6)
        brush_frame.pack(fill='x', pady=(0, 8))
        tool_row = ttk.Frame(brush_frame)
        tool_row.pack(fill='x')
        place_btn = ttk.Button(tool_row, text='Place block', style='ToolOn.TButton')
        place_btn.pack(side='left', expand=True, fill='x', padx=(0, 3))
        remove_btn = ttk.Button(tool_row, text='Remove', style='Tool.TButton')
        remove_btn.pack(side='left', expand=True, fill='x', padx=(3, 0))

        def set_tool(tool):
            state['tool'] = tool
            place_btn.configure(style='ToolOn.TButton' if tool == 'place' else 'Tool.TButton')
            remove_btn.configure(style='ToolOn.TButton' if tool == 'erase' else 'Tool.TButton')

        place_btn.configure(command=lambda: set_tool('place'))
        remove_btn.configure(command=lambda: set_tool('erase'))

        size_var = tk.IntVar(value=1)
        size_label = ttk.Label(brush_frame, text='Brush size: 1', style='Muted.TLabel')
        size_label.pack(anchor='w', pady=(6, 0))

        def on_size(v):
            size_var.set(int(round(float(v))))
            size_label.configure(text=f'Brush size: {size_var.get()}')

        size_scale = ttk.Scale(brush_frame, from_=1, to=4, orient='horizontal', command=on_size)
        size_scale.set(1)
        size_scale.pack(fill='x')

        mirror_var = tk.BooleanVar(value=True)
        mirror_check = ttk.Checkbutton(brush_frame, text='Apply selected symmetry automatically',
                                       variable=mirror_var)
        mirror_check.pack(anchor='w', pady=(6, 0))
        if sym:
            mirror_check.configure(state='disabled')
            ttk.Label(brush_frame, text='Symmetry is enforced by the selected mode.',
                      style='Hint.TLabel', wraplength=225).pack(anchor='w', padx=(20, 0))

        # slice actions
        slice_frame = ttk.LabelFrame(tools, text='Current slice', padding=6)
        slice_frame.pack(fill='x', pady=(0, 8))

        def close_sym():
            if not sym:
                return
            snap = bytes(blocks)
            for z in range(Z):
                for y in range(Y):
                    for x in range(X):
                        if not snap[idx(x, y, z)]:
                            continue
                        for move, _d in transforms:
                            u, v = move(x, y)
                            blocks[idx(u, v, z)] = 1

        def push_undo():
            state['undo'].append(bytes(blocks))
            if len(state['undo']) > cap:
                del state['undo'][0]
            state['redo'].clear()
            update_ur()

        def bulk(fn):
            push_undo()
            fn()
            close_sym()
            refresh_grid()
            draw_strip()
            update_stats()

        def slice_cells():
            cols, rows, _, _ = view_spec()
            for r in range(rows):
                for c in range(cols):
                    yield to_xyz(c, r, state['slice'])

        def fill_slice():
            for x, y, z in slice_cells():
                blocks[idx(x, y, z)] = 1

        def clear_slice():
            for x, y, z in slice_cells():
                blocks[idx(x, y, z)] = 0

        def invert_slice():
            for x, y, z in slice_cells():
                i = idx(x, y, z)
                blocks[i] = 0 if blocks[i] else 1

        def extrude_slice():
            v = state['view']
            for x, y, z in list(slice_cells()):
                value = blocks[idx(x, y, z)]
                if v == 'Top (X–Y)':
                    for zz in range(Z):
                        blocks[idx(x, y, zz)] = value
                elif v == 'Front (X–Z)':
                    for yy in range(Y):
                        blocks[idx(x, yy, z)] = value
                else:
                    for xx in range(X):
                        blocks[idx(xx, y, z)] = value

        for text, fn, r, c in (('Fill slice', fill_slice, 0, 0), ('Clear slice', clear_slice, 0, 1),
                               ('Invert slice', invert_slice, 1, 0), ('Extrude to all', extrude_slice, 1, 1)):
            ttk.Button(slice_frame, text=text, style='Tool.TButton',
                       command=lambda fn=fn: bulk(fn)).grid(row=r, column=c, sticky='ew', padx=2, pady=2)
        slice_frame.columnconfigure(0, weight=1)
        slice_frame.columnconfigure(1, weight=1)

        # whole volume + undo
        vol_frame = ttk.LabelFrame(tools, text='Volume', padding=6)
        vol_frame.pack(fill='x', pady=(0, 8))
        ttk.Button(vol_frame, text='Fill all', style='Tool.TButton',
                   command=lambda: bulk(lambda: blocks.__setitem__(slice(None), b'\x01' * n))).grid(
            row=0, column=0, sticky='ew', padx=2, pady=2)
        ttk.Button(vol_frame, text='Clear all', style='Tool.TButton',
                   command=lambda: bulk(lambda: blocks.__setitem__(slice(None), b'\x00' * n))).grid(
            row=0, column=1, sticky='ew', padx=2, pady=2)
        undo_btn = ttk.Button(vol_frame, text='Undo', style='Tool.TButton')
        undo_btn.grid(row=1, column=0, sticky='ew', padx=2, pady=2)
        redo_btn = ttk.Button(vol_frame, text='Redo', style='Tool.TButton')
        redo_btn.grid(row=1, column=1, sticky='ew', padx=2, pady=2)
        vol_frame.columnconfigure(0, weight=1)
        vol_frame.columnconfigure(1, weight=1)

        def restore(data):
            blocks[:] = data
            refresh_grid()
            draw_strip()
            update_stats()

        def undo(*_):
            if not state['undo']:
                return
            state['redo'].append(bytes(blocks))
            restore(state['undo'].pop())
            update_ur()

        def redo(*_):
            if not state['redo']:
                return
            state['undo'].append(bytes(blocks))
            restore(state['redo'].pop())
            update_ur()

        def update_ur():
            undo_btn.configure(state='normal' if state['undo'] else 'disabled')
            redo_btn.configure(state='normal' if state['redo'] else 'disabled')

        undo_btn.configure(command=undo)
        redo_btn.configure(command=redo)
        update_ur()

        # starting presets
        preset_frame = ttk.LabelFrame(tools, text='Start from preset', padding=6)
        preset_frame.pack(fill='x', pady=(0, 8))
        preset_var = tk.StringVar(value='Box')
        ttk.Combobox(preset_frame, textvariable=preset_var, state='readonly',
                     values=SHAPE_PRESETS, width=16).pack(fill='x')

        def apply_preset():
            name = preset_var.get()
            bulk(lambda: blocks.__setitem__(slice(None), _preset_bytes(name, X, Y, Z)))

        ttk.Button(preset_frame, text='Load preset', style='Ghost.TButton',
                   command=apply_preset).pack(fill='x', pady=(4, 0))

        # stats
        stats_frame = ttk.LabelFrame(tools, text='Blocks', padding=6)
        stats_frame.pack(fill='x', pady=(0, 8))
        total_var = tk.StringVar()
        slice_var = tk.StringVar()
        top_var = tk.StringVar()
        ttk.Label(stats_frame, textvariable=total_var, style='Stat.TLabel').pack(anchor='w')
        ttk.Label(stats_frame, textvariable=slice_var, style='Muted.TLabel').pack(anchor='w')
        top_label = ttk.Label(stats_frame, textvariable=top_var, style='Muted.TLabel')
        top_label.pack(anchor='w')

        def update_stats():
            total = sum(blocks)
            count = sum(blocks[idx(x, y, z)] for x, y, z in slice_cells())
            top_count = sum(blocks[(Z - 1) * X * Y:])
            total_var.set(f'Total: {total:,} / {n:,}')
            slice_var.set(f'Slice: {count:,} blocks')
            top_var.set(f'Top layer: {top_count:,} blocks')
            top_label.configure(style='Warn.TLabel' if top_count < S else 'Muted.TLabel')

        # projection + slice navigation
        nav = ttk.Frame(right)
        nav.pack(fill='x', pady=(0, 6))
        ttk.Label(nav, text='Projection').pack(side='left')
        view_var = tk.StringVar(value=state['view'])
        view_box = ttk.Combobox(nav, textvariable=view_var, state='readonly', width=14,
                                values=['Top (X–Y)', 'Front (X–Z)', 'Side (Y–Z)'])
        view_box.pack(side='left', padx=(4, 12))
        prev_btn = ttk.Button(nav, text='◀', width=3, style='Tool.TButton')
        prev_btn.pack(side='left')
        slice_label = ttk.Label(nav, text='', style='Stat.TLabel')
        slice_label.pack(side='left', padx=8)
        next_btn = ttk.Button(nav, text='▶', width=3, style='Tool.TButton')
        next_btn.pack(side='left')
        slice_scale = ttk.Scale(nav, from_=1, to=Z, orient='horizontal')
        slice_scale.pack(side='left', fill='x', expand=True, padx=(12, 0))

        # grid
        grid_frame = ttk.Frame(right)
        grid_frame.pack(fill='both', expand=True)
        canvas = tk.Canvas(grid_frame, background=PAL['canvas'], highlightthickness=0)
        xs = ttk.Scrollbar(grid_frame, orient='horizontal', command=canvas.xview)
        ys = ttk.Scrollbar(grid_frame, orient='vertical', command=canvas.yview)
        canvas.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        canvas.grid(row=0, column=0, sticky='nsew')
        ys.grid(row=0, column=1, sticky='ns')
        xs.grid(row=1, column=0, sticky='ew')
        grid_frame.rowconfigure(0, weight=1)
        grid_frame.columnconfigure(0, weight=1)

        grid_ids = []
        hover_id = None
        cs = 30

        def refresh_grid():
            cols, rows, _, _ = view_spec()
            s = state['slice']
            for r in range(rows):
                for c in range(cols):
                    x, y, z = to_xyz(c, r, s)
                    on = blocks[idx(x, y, z)]
                    canvas.itemconfigure(grid_ids[r * cols + c],
                                         fill=PAL['accent'] if on else PAL['field'],
                                         outline=PAL['accent_hi'] if on else PAL['border'])
            if hover_id is not None:
                canvas.tag_raise(hover_id)

        def build_grid():
            nonlocal grid_ids, hover_id, cs
            cols, rows, _, _ = view_spec()
            cs = max(14, min(34, 620 // max(cols, rows)))
            canvas.delete('all')
            grid_ids = []
            for r in range(rows):
                for c in range(cols):
                    x0, y0 = c * cs, r * cs
                    grid_ids.append(canvas.create_rectangle(x0, y0, x0 + cs - 2, y0 + cs - 2,
                                                            fill=PAL['field'], outline=PAL['border']))
            hover_id = canvas.create_rectangle(-100, -100, -90, -90, outline=PAL['cyan'], width=2)
            canvas.configure(scrollregion=(0, 0, cols * cs, rows * cs))
            refresh_grid()

        # layer overview strip
        tcell = max(2, min(6, 72 // max(X, Y)))
        tw, th = tcell * X, tcell * Y
        pitch = tw + 18
        strip = tk.Canvas(right, height=th + 34, background=PAL['canvas'], highlightthickness=0)
        strip.pack(fill='x', pady=(8, 0))
        strip.configure(scrollregion=(0, 0, Z * pitch + 16, th + 34))

        def draw_thumb(z):
            strip.delete(f'th{z}')
            ox, oy = 8 + z * pitch, 6
            strip.create_rectangle(ox - 2, oy - 2, ox + tw + 2, oy + th + 2,
                                   fill=PAL['surface'], outline=PAL['border'], tags=f'th{z}')
            for y in range(Y):
                for x in range(X):
                    if blocks[idx(x, y, z)]:
                        strip.create_rectangle(ox + x * tcell, oy + y * tcell,
                                               ox + (x + 1) * tcell - 1, oy + (y + 1) * tcell - 1,
                                               fill=PAL['accent'], outline='', tags=f'th{z}')
            strip.create_text(ox + tw / 2, oy + th + 12, text=f'L{z + 1}',
                              fill=PAL['muted'], font=(UI_FONT, 8), tags=f'th{z}')

        def move_active():
            strip.delete('act')
            if state['view'] != 'Top (X–Y)':
                return
            ox, oy = 8 + state['slice'] * pitch, 6
            strip.create_rectangle(ox - 4, oy - 4, ox + tw + 4, oy + th + 4,
                                   outline=PAL['cyan'], width=2, tags='act')

        def draw_strip():
            strip.delete('all')
            for z in range(Z):
                draw_thumb(z)
            move_active()

        nav_lock = {'busy': False}

        def select_slice(s, force=False):
            # ttk.Scale.set() re-invokes its own -command: block re-entry.
            if nav_lock['busy']:
                return
            _, _, count, name = view_spec()
            s = max(0, min(count - 1, int(s)))
            changed = s != state['slice']
            nav_lock['busy'] = True
            try:
                slice_scale.set(s + 1)
                if changed or force:
                    state['slice'] = s
                    slice_label.configure(text=f'{name} {s + 1} / {count}')
                    refresh_grid()
                    move_active()
                    update_stats()
            finally:
                nav_lock['busy'] = False

        def set_view(*_):
            state['view'] = view_var.get()
            state['slice'] = 0
            _, _, count, _name = view_spec()
            slice_scale.configure(from_=1, to=count)
            build_grid()
            select_slice(0, force=True)

        def jump_layer(z):
            view_var.set('Top (X–Y)')
            state['view'] = 'Top (X–Y)'
            state['slice'] = max(0, min(Z - 1, z))
            slice_scale.configure(from_=1, to=Z)
            build_grid()
            select_slice(state['slice'], force=True)

        prev_btn.configure(command=lambda: select_slice(state['slice'] - 1))
        next_btn.configure(command=lambda: select_slice(state['slice'] + 1))
        slice_scale.configure(command=lambda v: select_slice(int(round(float(v))) - 1))
        view_box.bind('<<ComboboxSelected>>', set_view)
        strip.bind('<Button-1>', lambda e: jump_layer(int((strip.canvasx(e.x) - 8) // pitch)))

        # painting
        def cell_from_event(e):
            cols, rows, _, _ = view_spec()
            c = int(canvas.canvasx(e.x) // cs)
            r = int(canvas.canvasy(e.y) // cs)
            if 0 <= c < cols and 0 <= r < rows:
                return c, r
            return None

        def apply_at(c, r, erase):
            value = 0 if erase else 1
            rad = max(0, size_var.get() - 1)
            cols, rows, _, _ = view_spec()
            used = transforms if (sym or mirror_var.get()) else transforms[:1]
            changed = set()
            for dr in range(-rad, rad + 1):
                for dc in range(-rad, rad + 1):
                    cc, rr = c + dc, r + dr
                    if not (0 <= cc < cols and 0 <= rr < rows):
                        continue
                    x, y, z = to_xyz(cc, rr, state['slice'])
                    for move, _d in used:
                        u, v = move(x, y)
                        i = idx(u, v, z)
                        if blocks[i] != value:
                            blocks[i] = value
                            changed.add(i)
            if not changed:
                return
            layers = set()
            for i in changed:
                x = i % X
                y = (i // X) % Y
                z = i // (X * Y)
                layers.add(z)
                rc = from_xyz(x, y, z)
                if rc is not None:
                    cc, rr = rc
                    canvas.itemconfigure(grid_ids[rr * cols + cc],
                                         fill=PAL['accent'] if value else PAL['field'],
                                         outline=PAL['accent_hi'] if value else PAL['border'])
            canvas.tag_raise(hover_id)
            for z in layers:
                draw_thumb(z)
            move_active()
            update_stats()

        def on_press(e):
            cell = cell_from_event(e)
            if cell is None:
                return
            push_undo()
            state['drag'] = True
            state['erase'] = (e.num == 3) or state['tool'] == 'erase'
            apply_at(cell[0], cell[1], state['erase'])

        def on_drag(e):
            if not state['drag']:
                return
            cell = cell_from_event(e)
            if cell is not None:
                apply_at(cell[0], cell[1], state['erase'])

        def on_release(_e):
            state['drag'] = False

        def on_hover(e):
            cell = cell_from_event(e)
            if cell is None:
                canvas.coords(hover_id, -100, -100, -90, -90)
                return
            x0, y0 = cell[0] * cs, cell[1] * cs
            canvas.coords(hover_id, x0 - 1, y0 - 1, x0 + cs - 1, y0 + cs - 1)
            canvas.tag_raise(hover_id)

        canvas.bind('<ButtonPress-1>', on_press)
        canvas.bind('<B1-Motion>', on_drag)
        canvas.bind('<ButtonRelease-1>', on_release)
        canvas.bind('<ButtonPress-3>', on_press)
        canvas.bind('<B3-Motion>', on_drag)
        canvas.bind('<ButtonRelease-3>', on_release)
        canvas.bind('<Motion>', on_hover)
        canvas.bind('<Leave>', lambda _e: canvas.coords(hover_id, -100, -100, -90, -90))

        # bottom bar
        bottom = ttk.Frame(dlg, padding=(10, 6))
        bottom.pack(fill='x', side='bottom')
        ttk.Label(bottom, text='Ctrl+Z undo · Ctrl+Y redo · Ctrl+Enter apply · layer strip jumps to Top view',
                  style='Hint.TLabel').pack(side='left')

        def apply_shape(*_):
            if not sum(blocks):
                messagebox.showerror('Shape editor', 'The shape is empty — place at least one block.', parent=dlg)
                return
            if sym:
                snap = bytes(blocks)
                for z in range(Z):
                    for y in range(Y):
                        for x in range(X):
                            if not snap[idx(x, y, z)]:
                                continue
                            for move, _d in transforms:
                                u, v = move(x, y)
                                if not blocks[idx(u, v, z)]:
                                    messagebox.showerror('Shape editor',
                                                         'The shape is not symmetric. Enable automatic symmetry.',
                                                         parent=dlg)
                                    return
            self.shape_config = {'key': key, 'blocks': bytes(blocks)}
            self.vars['shape'].set('Custom')
            self._update_option_states()
            dlg.destroy()

        ttk.Button(bottom, text='Use this shape', style='Accent.TButton',
                   command=apply_shape).pack(side='right')
        ttk.Button(bottom, text='Cancel', style='Ghost.TButton',
                   command=dlg.destroy).pack(side='right', padx=6)

        dlg.bind('<Control-z>', undo)
        dlg.bind('<Control-y>', redo)
        dlg.bind('<Control-Return>', apply_shape)
        dlg.bind('<Escape>', lambda _e: dlg.destroy())
        dlg.protocol('WM_DELETE_WINDOW', dlg.destroy)

        build_grid()
        draw_strip()
        select_slice(0, force=True)

    # -- outlet editor ------------------------------------------------------
    def edit_outlet_pattern(self):
        """Mark outlet faces on any of the six projections of the volume."""
        if self.running:
            return
        key = self._pattern_key()
        if not key or min(key[:4]) < 1:
            messagebox.showerror('Outlets', 'Enter valid X, Y, Z and section values first.')
            return
        X, Y, Z, S, shape = key[:5]
        if shape == 'Custom' and (not self.shape_config or self.shape_config['key'] != (X, Y, Z)):
            messagebox.showerror('Outlets', 'Build the shape in the Shape editor first.')
            return
        sym = SYM_MAP[self.vars['sym'].get()]
        if (sym == 5 and X != Y) or (sym and S > 1 and S % 2):
            messagebox.showerror('Outlets', 'This symmetry does not fit the size or section count.')
            return

        eff = self._exists_bytes()

        def exists(x, y, z):
            return bool(eff[x + X * (y + Y * z)])

        views = {
            'Top': (4, X, Y, lambda c, r: [(c, r, Z - 1)],
                    'columns: left → right, rows: front → back'),
            'Bottom': (5, X, Y, lambda c, r: [(c, r, 0)],
                       'columns: left → right, rows: front → back'),
            'Front (nose)': (3, X, Z, lambda c, r: [(c, y, Z - 1 - r) for y in range(Y)],
                             'columns: left → right, rows: top → bottom'),
            'Back': (2, X, Z, lambda c, r: [(c, y, Z - 1 - r) for y in reversed(range(Y))],
                     'columns: left → right, rows: top → bottom'),
            'Left': (1, Y, Z, lambda c, r: [(x, c, Z - 1 - r) for x in range(X)],
                     'columns: front → back, rows: top → bottom'),
            'Right': (0, Y, Z, lambda c, r: [(x, c, Z - 1 - r) for x in reversed(range(X))],
                      'columns: front → back, rows: top → bottom'),
        }
        transforms = _editor_transforms(sym, X, Y)
        saved = self.outlet_pattern_config
        marks = dict(saved['marks']) if saved and saved['key'] == key else {}

        dialog = tk.Toplevel(self.root)
        dialog.title('Section outlets')
        dialog.configure(bg=PAL['bg'])
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.geometry('780x640')
        dialog.minsize(640, 520)
        _dark_titlebar(dialog, self.theme_mode == 'dark')

        view_var = tk.StringVar(value='Top')
        paint_var = tk.StringVar(value='Section 1')
        mirror_var = tk.BooleanVar(value=True)

        bar = ttk.Frame(dialog, padding=6)
        bar.pack(fill='x')
        ttk.Label(bar, text='Projection').pack(side='left')
        view_box = ttk.Combobox(bar, textvariable=view_var, values=list(views),
                                state='readonly', width=14)
        view_box.pack(side='left', padx=(4, 12))
        ttk.Label(bar, text='Paint').pack(side='left')
        ttk.Combobox(bar, textvariable=paint_var, state='readonly', width=12,
                     values=['Erase'] + [f'Section {i + 1}' for i in range(S)]).pack(side='left', padx=4)
        ttk.Checkbutton(dialog, text='Apply selected symmetry automatically',
                        variable=mirror_var).pack(anchor='w', padx=6)
        hint = ttk.Label(dialog, padding=(6, 0), style='Muted.TLabel')
        hint.pack(anchor='w')

        buttons = ttk.Frame(dialog, padding=6)
        buttons.pack(side='bottom', fill='x')
        body = ttk.Frame(dialog)
        body.pack(fill='both', expand=True, padx=6, pady=6)
        canvas = tk.Canvas(body, width=520, height=420, background=PAL['canvas'], highlightthickness=0)
        xs = ttk.Scrollbar(body, orient='horizontal', command=canvas.xview)
        ys = ttk.Scrollbar(body, orient='vertical', command=canvas.yview)
        canvas.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        canvas.grid(row=0, column=0, sticky='nsew')
        ys.grid(row=0, column=1, sticky='ns')
        xs.grid(row=1, column=0, sticky='ew')
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)

        size = 30
        colors = PAL['sect']
        hover_id = None

        def cell_at(column, row):
            _, _, _, candidates, _ = views[view_var.get()]
            for x, y, z in candidates(column, row):
                if exists(x, y, z):
                    return x, y, z
            return None

        def draw(*_):
            nonlocal hover_id
            direction, columns, rows, _, text = views[view_var.get()]
            hint.configure(text=text)
            canvas.delete('all')
            for row in range(rows):
                for column in range(columns):
                    cell = cell_at(column, row)
                    if cell is None:
                        continue
                    index = cell[0] + X * (cell[1] + Y * cell[2])
                    owner = marks.get((index, direction), 0)
                    x0, y0 = column * size, row * size
                    canvas.create_rectangle(x0, y0, x0 + size - 2, y0 + size - 2,
                                            fill=colors[(owner - 1) % len(colors)] if owner else PAL['surface'],
                                            outline=PAL['border'])
                    if owner:
                        canvas.create_text(x0 + size / 2 - 1, y0 + size / 2 - 1, text=str(owner),
                                           fill=PAL['accent_ink'], font=(UI_FONT, 9, 'bold'))
            hover_id = canvas.create_rectangle(-100, -100, -90, -90, outline=PAL['cyan'], width=2)
            canvas.configure(scrollregion=(0, 0, columns * size, rows * size))

        def paint(event):
            column, row = int(canvas.canvasx(event.x) // size), int(canvas.canvasy(event.y) // size)
            direction, columns, rows, _, _ = views[view_var.get()]
            if not (0 <= column < columns and 0 <= row < rows):
                return
            cell = cell_at(column, row)
            if cell is None:
                return
            x, y, z = cell
            owner = 0 if paint_var.get() == 'Erase' else int(paint_var.get().split()[1])
            used = transforms if mirror_var.get() else transforms[:1]
            for k, (move, dirs) in enumerate(used):
                u, v = move(x, y)
                index = u + X * (v + Y * z)
                if not owner:
                    marks.pop((index, dirs[direction]), None)
                    continue
                section = _section_after_transform(sym, S, k, owner - 1) + 1
                for other in range(6):
                    if marks.get((index, other), section) != section:
                        marks.pop((index, other), None)
                marks[(index, dirs[direction])] = section
            draw()

        def on_hover(event):
            if hover_id is None:
                return
            column = int(canvas.canvasx(event.x) // size)
            row = int(canvas.canvasy(event.y) // size)
            _, columns, rows, _, _ = views[view_var.get()]
            if 0 <= column < columns and 0 <= row < rows and cell_at(column, row) is not None:
                x0, y0 = column * size, row * size
                canvas.coords(hover_id, x0 - 1, y0 - 1, x0 + size - 1, y0 + size - 1)
                canvas.tag_raise(hover_id)
            else:
                canvas.coords(hover_id, -100, -100, -90, -90)

        def apply_pattern(*_):
            missing = [str(i + 1) for i in range(S) if (i + 1) not in marks.values()]
            if marks and missing:
                messagebox.showerror('Outlets',
                                     'Every section needs at least one outlet. Missing: ' + ', '.join(missing),
                                     parent=dialog)
                return
            self.outlet_pattern_config = {'key': key, 'marks': dict(marks)} if marks else None
            self.pattern_enabled_var.set(bool(marks))
            self._update_option_states()
            dialog.destroy()

        ttk.Button(buttons, text='Apply Pattern', style='Accent.TButton',
                   command=apply_pattern).pack(side='right')
        ttk.Button(buttons, text='Cancel', style='Ghost.TButton',
                   command=dialog.destroy).pack(side='right', padx=6)
        ttk.Button(buttons, text='Clear all', style='Tool.TButton',
                   command=lambda: (marks.clear(), draw())).pack(side='left')

        canvas.bind('<Button-1>', paint)
        canvas.bind('<Motion>', on_hover)
        view_box.bind('<<ComboboxSelected>>', draw)
        dialog.bind('<Control-Return>', apply_pattern)
        dialog.bind('<Escape>', lambda _e: dialog.destroy())
        draw()

    # -- config / search ----------------------------------------------------
    def _read_config(self):
        try:
            x = int(self.vars['X'].get())
            y = int(self.vars['Y'].get())
            z = int(self.vars['Z'].get())
            sections = int(self.vars['S'].get())
            tolerance = int(self.vars['tol'].get())
            iterations = int(self.vars['iters'].get())
        except ValueError:
            raise ValueError('X, Y, Z, sections, tolerance, and iterations must be integers.')
        if min(x, y, z) <= 1 or iterations <= 0 or tolerance < 0:
            raise ValueError('Check the dimensions (must be greater than 1), iteration count, and section tolerance.')
        if sections < 1:
            raise ValueError('The number of sections must be an integer greater than or equal to 1.')

        symmetry = SYM_MAP[self.vars['sym'].get()]
        mode = self.vars['shape'].get()
        shape_blocks = []
        if mode == 'Custom':
            cfg = self.shape_config
            if not cfg or cfg['key'] != (x, y, z):
                raise ValueError('No editor shape for this size. Open Shape editor… and apply it, or pick Square / Circle.')
            shape_blocks = list(cfg['blocks'])
            if not any(shape_blocks):
                raise ValueError('The editor shape is empty. Place at least one block.')

        outlet_pattern = []
        if self.pattern_enabled_var.get():
            saved = self.outlet_pattern_config
            if not saved or saved['key'] != self._pattern_key():
                raise ValueError('The outlet pattern is missing or no longer matches the size / shape / sections. '
                                 'Open Edit outlets… and apply it again.')
            for (cell, direction), section in sorted(saved['marks'].items()):
                outlet_pattern += [cell, direction, section]

        try:
            gauges = [int(v) for v in self.vars['gauge'].get().replace(';', ',').split(',') if v.strip()]
        except ValueError:
            raise ValueError('Gauge must be a number, or a comma-separated list with one number per section.')
        if len(gauges) == 1:
            gauges *= sections
        if len(gauges) != sections or any(g < 1000 or g > 2000 or g % 50 for g in gauges):
            raise ValueError('Give one gauge, or one per section: 1000 to 2000 mm in steps of 50.')

        return {
            'boosters': [(g - 1000) // 50 for g in gauges],
            'X': x, 'Y': y, 'Z': z, 'S': sections, 'tol': tolerance,
            'area': 0, 'iters': iterations,
            'sym': symmetry,
            'center': bool(self.center_var.get()) and sections == 1,
            'hard': bool(self.hard_var.get()),
            'equal': bool(self.hard_var.get() and self.equal_var.get()),
            'round': mode == 'Circle',
            'shape': shape_blocks,
            'outlet_pattern': outlet_pattern,
        }

    def start_search(self):
        if self.running:
            return
        try:
            config = self._read_config()
            engine = NativeCRAMEngine(config)
        except Exception as exc:
            messagebox.showerror('Invalid Settings', str(exc))
            self.status_var.set(str(exc))
            return

        self.engine = None
        self.running = True
        self.stop_event = threading.Event()
        self.find_btn.configure(state='disabled')
        self.stop_btn.configure(state='normal')
        self.export_btn.configure(state='disabled')
        self.shape_edit_btn.configure(state='disabled')
        self.pattern_edit_btn.configure(state='disabled')
        self.progress.configure(value=0, maximum=config['iters'])
        self.status_var.set('Preparing search…')
        self.result_label.configure(text='Searching for a valid layout…')
        self.canvas.delete('all')

        def run_worker():
            try:
                while engine.it < engine.iters and not self.stop_event.is_set():
                    engine.search(5000, self.stop_event)
                    self.events.put(('progress', engine.it, engine.best['p']))
                engine.collect_result()
                self.events.put(('finished', engine, self.stop_event.is_set()))
            except Exception as exc:
                self.events.put(('error', str(exc)))

        self.worker = threading.Thread(target=run_worker, daemon=True)
        self.worker.start()

    def stop_search(self):
        if self.running and self.stop_event is not None:
            self.stop_event.set()
            self.status_var.set('Stopping search…')
            self.stop_btn.configure(state='disabled')

    def _poll_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == 'progress':
                    _tag, iteration, points = event
                    self.progress.configure(value=iteration)
                    self.status_var.set(f'{iteration:,} / {int(self.progress.cget("maximum")):,}, best result: {points}')
                elif event[0] == 'finished':
                    _tag, engine, was_stopped = event
                    self.engine = engine
                    self.running = False
                    self.find_btn.configure(state='normal')
                    self.stop_btn.configure(state='disabled')
                    self.shape_edit_btn.configure(state='normal')
                    self.pattern_edit_btn.configure(state='normal')
                    self.progress.configure(value=engine.it)
                    if engine.best['w']:
                        self.export_btn.configure(state='normal')
                        state = 'Stopped' if was_stopped else 'Search completed'
                        self.status_var.set(f'{state}. Iterations: {engine.it:,}. Best result: {engine.best["p"]}.')
                        self._render_result(engine)
                    else:
                        self.export_btn.configure(state='disabled')
                        state = 'Stopped' if was_stopped else 'Search completed'
                        self.status_var.set(f'{state}. No valid layout found.')
                        self.result_label.configure(text='No valid layout found. Increase the volume, iteration count, '
                                                         'or allowed section difference.')
                        self.canvas.delete('all')
                elif event[0] == 'error':
                    self.running = False
                    self.find_btn.configure(state='normal')
                    self.stop_btn.configure(state='disabled')
                    self.export_btn.configure(state='disabled')
                    self.shape_edit_btn.configure(state='normal')
                    self.pattern_edit_btn.configure(state='normal')
                    self.status_var.set('Search error.')
                    messagebox.showerror('Generator Error', event[1])
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

    # -- preview ------------------------------------------------------------
    def _render_result(self, engine):
        best = engine.best
        suffix = ''
        if engine.S > 1:
            suffix = ' (' + ', '.join(f'section {i + 1}: {p}' for i, p in enumerate(best['pts'])) + ')'
        legends = ('Gray — packer (arrows point toward compactors); '
                   'green — compactor (number = point count); colored — connector')
        if engine.S > 1:
            legends += ' (arrows show open faces)'
        legends += '; each section has an upward-facing outlet connector on the top layer (▲)'
        if any(engine.boosters):
            legends += ('; orange — chamber booster; gauge: '
                        + ', '.join(f'{1000 + 50 * b} mm' for b in engine.boosters))
        if engine.hard:
            legends += '; compactors are not shared between sections'
        if getattr(engine, 'shape_blocks', None):
            legends += '; volume built in the shape editor'
        if engine.AREA:
            legends += '; yellow outline — outlet area'
        if getattr(engine, 'outletM', None) and any(engine.outletM):
            legends += '; magenta inner outline — mandatory outlet cell'
        if getattr(engine, 'compactor_counts', None):
            suffix += f' — {engine.compactor_counts[0]} compactors in each section'
        self.result_label.configure(text=f'Compactor points: {best["p"]}{suffix}\n{legends}.')

        self.canvas.configure(background=PAL['canvas'])
        self.canvas.delete('all')
        cell_size = 30
        layer_gap = 24
        layer_width = engine.X * cell_size + layer_gap
        layer_height = 28 + engine.Y * cell_size + 12
        total_width = max(1, engine.Z * layer_width + 12)
        total_height = max(1, layer_height + 12)

        for z in range(engine.Z):
            ox = 8 + z * layer_width
            oy = 8
            self.canvas.create_text(ox, oy, anchor='nw', text=f'Layer {z + 1}',
                                    font=(UI_FONT, 10, 'bold'), fill=PAL['title'])
            for y in range(engine.Y):
                for x in range(engine.X):
                    i = x + engine.X * (y + engine.Y * z)
                    if engine.g[i] < 0:
                        continue
                    t = best['w']['type'][i]
                    x0 = ox + x * cell_size
                    y0 = oy + 22 + y * cell_size
                    x1 = x0 + cell_size - 1
                    y1 = y0 + cell_size - 1

                    if t == 1:
                        fill = PAL['packer']
                        arrow_chars = [AR[d] for d in range(6)
                                       if ((63 ^ SYS[best['w']['ori'][i]]) >> d) & 1]
                        label = ''.join(arrow_chars)
                        outline = PAL['packer_line']
                    elif t == 2:
                        hue = ((200 + best['w']['own'][i] * 137.5) % 360) / 360.0
                        rgb = colorsys.hls_to_rgb(hue, .62, .55)
                        fill = '#%02x%02x%02x' % tuple(round(c * 255) for c in rgb)
                        arrow_chars = ([AR[d] for d in range(6)
                                        if (best['w']['face'][i] >> d) & 1]
                                       if engine.S > 1 else [])
                        label = ('\n'.join(''.join(arrow_chars[j:j + 3])
                                           for j in range(0, len(arrow_chars), 3))
                                 if engine.S > 1 else '✚')
                        outline = PAL['con_line']
                    elif t == 4:
                        fill = PAL['boost']
                        arrow_chars = [AR[d] for d in range(6) if (best['w']['face'][i] >> d) & 1]
                        label = '\n'.join(''.join(arrow_chars[j:j + 3])
                                          for j in range(0, len(arrow_chars), 3))
                        outline = PAL['boost_line']
                    elif t == 3:
                        fill = PAL['comp']
                        count = 0
                        for d in range(6):
                            neighbor = engine.nb[i * 6 + d]
                            if (neighbor >= 0 and best['w']['type'][neighbor] == 1
                                    and not (SYS[best['w']['ori'][neighbor]] >> OPP[d] & 1)):
                                count += 1
                        label = str(count)
                        outline = PAL['comp_line']
                    else:
                        fill = PAL['cell_empty']
                        label = ''
                        outline = PAL['cell_line']

                    dash = (3, 2) if t == 0 else None
                    self.canvas.create_rectangle(x0, y0, x1, y1, fill=fill,
                                                 outline=outline, width=1, dash=dash)
                    if label:
                        self.canvas.create_text((x0 + x1) / 2, (y0 + y1) / 2,
                                                text=label, fill=PAL['ink'], justify='center',
                                                font=(UI_FONT, 6 if t != 3 else 10,
                                                      'bold' if t == 3 else 'normal'))
                    if engine.areaM[i]:
                        self.canvas.create_rectangle(x0 + 1, y0 + 1, x1 - 1, y1 - 1,
                                                     outline=PAL['amber'], width=2)
                    if getattr(engine, 'outletM', None) and engine.outletM[i]:
                        self.canvas.create_rectangle(x0 + 3, y0 + 3, x1 - 3, y1 - 3,
                                                     outline=PAL['magenta'], width=3)

        self.canvas.configure(scrollregion=(0, 0, total_width, total_height))
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)

    def export_blueprint(self):
        if not self.engine or not self.engine.best['w']:
            messagebox.showinfo('Export', 'Find a valid layout first.')
            return
        engine = self.engine
        name = f'CRAM_{engine.X}x{engine.Y}x{engine.Z}_{engine.best["p"]}'
        suggested = name + '.blueprint'
        path = filedialog.asksaveasfilename(
            title='Save blueprint',
            initialfile=suggested,
            defaultextension='.blueprint',
            filetypes=[('Blueprint', '*.blueprint'), ('JSON', '*.json'), ('All files', '*.*')]
        )
        if not path:
            return
        try:
            data = engine.make_blueprint(name)
            Path(path).write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')),
                                  encoding='utf-8')
            self.status_var.set(f'Exported: {path}')
            messagebox.showinfo('Export Complete', f'File saved:\n{path}')
        except Exception as exc:
            messagebox.showerror('Export Error', str(exc))


def main():
    root = tk.Tk()
    CRAMApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()