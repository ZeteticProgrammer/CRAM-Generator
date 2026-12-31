#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Blueprint import for CRAM Generator.
Reads a From the Depths .blueprint, turns its blocks into a voxel volume and
returns it to the generator as a Custom shape (the same format the shape editor uses).
"""
from __future__ import annotations

import json
from collections import deque
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

SOURCE_MAX = 2_000_000      # largest source bounding box we are willing to voxelize
MAX_CELLS = 200_000         # largest volume the search engine should receive
PREVIEW_RUN_LIMIT = 15000   # above this the preview switches to fill-level bars

DIRS6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))

# blueprint (bx, by, bz) -> generator (u, v, w) with w pointing up.
# '+Y' is the exact inverse of the exporter's [x, z + 1, -y] mapping.
UP_MAPS = {
    '+Y (game up)': lambda p: (p[0], -p[2], p[1]),
    '-Y': lambda p: (p[0], p[2], -p[1]),
    '+Z': lambda p: (p[0], p[1], p[2]),
    '-Z': lambda p: (p[0], -p[1], -p[2]),
    '+X': lambda p: (p[1], p[2], p[0]),
    '-X': lambda p: (-p[1], p[2], -p[0]),
}


def _sym_maps(sym, X, Y):
    ident = lambda x, y: (x, y)
    fx = lambda x, y: (X - 1 - x, y)
    fy = lambda x, y: (x, Y - 1 - y)
    r2 = lambda x, y: (X - 1 - x, Y - 1 - y)
    r1 = lambda x, y: (X - 1 - y, x)
    r3 = lambda x, y: (y, Y - 1 - x)
    return [[ident], [ident, fx], [ident, fy], [ident, fx, fy, r2],
            [ident, r2], [ident, r1, r2, r3]][sym]


# Multi-cell blocks: item GUID -> length in metres. A blueprint stores only the first cell
# and the rotation code, so beams of another material have to be added here by GUID.
BEAM_LENGTHS = {
    '8f9dbf41-6c2d-4e7b-855d-b2432c6942a2': 2,
    '649f2aec-6f59-4157-ac01-0122ce2e6dad': 3,
    '9411e401-27da-4546-b805-3334f200f055': 4,
}

# rotation code (BLR) -> direction in which a block extends, in blueprint axes
_PZ, _NZ, _PX, _NX, _PY, _NY = (0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)
FORWARD = (_PZ, _PX, _NZ, _NX, _NY, _NY, _NY, _NY, _PY, _PY, _PY, _PY,
           _PZ, _PX, _NZ, _NX, _PZ, _NZ, _PZ, _NZ, _PX, _NX, _PX, _NX)


def _number(value):
    return int(round(float(value)))


def _position(entry):
    if isinstance(entry, str):
        parts = entry.replace(';', ',').split(',')
    elif isinstance(entry, (list, tuple)):
        parts = entry
    else:
        return None

    if len(parts) < 3:
        return None

    try:
        return _number(parts[0]), _number(parts[1]), _number(parts[2])
    except (TypeError, ValueError):
        return None


def load_blueprint(path):
    """Parse a .blueprint file into positions, item ids and a little metadata."""
    text = Path(path).read_text(encoding='utf-8-sig', errors='replace')
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError('This file is not a blueprint object.')

    bp = data.get('Blueprint')
    if not isinstance(bp, dict):
        bp = data

    raw = bp.get('BLP') or bp.get('BlockPositions') or bp.get('Blocks')
    if not isinstance(raw, list) or not raw:
        raise ValueError('No block positions (BLP) found in this file.')

    ids = bp.get('BlockIds') or bp.get('BlockIDs') or []
    positions, items = [], []
    rotations = bp.get('BLR') or []
    dictionary = data.get('ItemDictionary') or bp.get('ItemDictionary') or {}
    beams = 0

    for i, entry in enumerate(raw):
        point = _position(entry)
        if point is None:
            continue

        try:
            item = int(ids[i]) if i < len(ids) else 0
        except (TypeError, ValueError):
            item = 0

        length = BEAM_LENGTHS.get(str(dictionary.get(str(item), '')).lower(), 1)
        direction = (0, 0, 0)
        if length > 1:
            try:
                direction = FORWARD[int(rotations[i])]
                beams += 1
            except (IndexError, TypeError, ValueError):
                length = 1

        for step in range(length):
            positions.append(tuple(point[a] + step * direction[a] for a in range(3)))
            items.append(item)

    if not positions:
        raise ValueError('Could not read any block coordinates from this file.')

    subs = bp.get('SCs')
    return {
        'name': str(data.get('Name') or bp.get('blueprintName') or Path(path).stem),
        'path': str(path),
        'positions': positions,
        'items': items,
        'subobjects': len(subs) if isinstance(subs, list) else 0,
        'total': len(raw),
        'beams': beams,
    }


class Volume:
    __slots__ = ('X', 'Y', 'Z', 'cells')

    def __init__(self, X, Y, Z, cells=None):
        self.X, self.Y, self.Z = X, Y, Z
        self.cells = bytearray(X * Y * Z) if cells is None else bytearray(cells)

    def idx(self, x, y, z):
        return x + self.X * (y + self.Y * z)

    def count(self):
        return sum(self.cells)

    def top_count(self):
        return sum(self.cells[(self.Z - 1) * self.X * self.Y:])


def volume_from_points(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    zs = [p[2] for p in points]
    x0, y0, z0 = min(xs), min(ys), min(zs)
    X, Y, Z = max(xs) - x0 + 1, max(ys) - y0 + 1, max(zs) - z0 + 1

    if X * Y * Z > SOURCE_MAX:
        raise ValueError(f'The blueprint bounding box is {X}×{Y}×{Z} — too large to voxelize. '
                         'Use a smaller blueprint or exclude block types.')

    vol = Volume(X, Y, Z)
    for x, y, z in points:
        vol.cells[vol.idx(x - x0, y - y0, z - z0)] = 1
    return vol


def orient(points, up, quarter, mirror):
    map_up = UP_MAPS[up]
    out = []
    for point in points:
        u, v, w = map_up(point)
        for _ in range(quarter % 4):
            u, v = -v, u
        if mirror:
            u = -u
        out.append((u, v, w))
    return out


def shell(vol):
    """Keep only blocks with at least one exposed face."""
    X, Y, Z = vol.X, vol.Y, vol.Z
    out = Volume(X, Y, Z)
    for z in range(Z):
        for y in range(Y):
            for x in range(X):
                i = vol.idx(x, y, z)
                if not vol.cells[i]:
                    continue
                for dx, dy, dz in DIRS6:
                    u, v, w = x + dx, y + dy, z + dz
                    if not (0 <= u < X and 0 <= v < Y and 0 <= w < Z) or not vol.cells[vol.idx(u, v, w)]:
                        out.cells[i] = 1
                        break
    return out


def solid(vol):
    """Fill every interior cavity that is not reachable from outside the box."""
    X, Y, Z = vol.X, vol.Y, vol.Z
    seen = bytearray(X * Y * Z)
    queue = deque()

    def push(x, y, z):
        i = vol.idx(x, y, z)
        if not vol.cells[i] and not seen[i]:
            seen[i] = 1
            queue.append((x, y, z))

    for x in range(X):
        for y in range(Y):
            push(x, y, 0)
            push(x, y, Z - 1)
    for x in range(X):
        for z in range(Z):
            push(x, 0, z)
            push(x, Y - 1, z)
    for y in range(Y):
        for z in range(Z):
            push(0, y, z)
            push(X - 1, y, z)

    while queue:
        x, y, z = queue.popleft()
        for dx, dy, dz in DIRS6:
            u, v, w = x + dx, y + dy, z + dz
            if 0 <= u < X and 0 <= v < Y and 0 <= w < Z:
                push(u, v, w)

    out = Volume(X, Y, Z, vol.cells)
    for i in range(X * Y * Z):
        if not vol.cells[i] and not seen[i]:
            out.cells[i] = 1
    return out


def fit(vol, target, rule):
    """Scale the volume into the target box by voxel binning."""
    TX, TY, TZ = target
    X, Y, Z = vol.X, vol.Y, vol.Z

    counts = [0] * (TX * TY * TZ)
    for z in range(Z):
        tz = min(TZ - 1, (z * TZ) // Z)
        for y in range(Y):
            ty = min(TY - 1, (y * TY) // Y)
            row = X * (y + Y * z)
            for x in range(X):
                if vol.cells[row + x]:
                    tx = min(TX - 1, (x * TX) // X)
                    counts[tx + TX * (ty + TY * tz)] += 1

    sizes_x = [0] * TX
    sizes_y = [0] * TY
    sizes_z = [0] * TZ
    for x in range(X):
        sizes_x[min(TX - 1, (x * TX) // X)] += 1
    for y in range(Y):
        sizes_y[min(TY - 1, (y * TY) // Y)] += 1
    for z in range(Z):
        sizes_z[min(TZ - 1, (z * TZ) // Z)] += 1

    out = Volume(TX, TY, TZ)
    for tz in range(TZ):
        for ty in range(TY):
            for tx in range(TX):
                i = tx + TX * (ty + TY * tz)
                need = sizes_x[tx] * sizes_y[ty] * sizes_z[tz]
                got = counts[i]
                if rule == 'Any block':
                    ok = got > 0
                elif rule == 'Fully filled':
                    ok = need > 0 and got >= need
                else:
                    ok = need > 0 and got * 2 >= need
                out.cells[i] = 1 if ok else 0
    return out


def place(vol, target):
    """Center the volume inside the target box and crop whatever sticks out."""
    TX, TY, TZ = target
    out = Volume(TX, TY, TZ)
    ox, oy, oz = (TX - vol.X) // 2, (TY - vol.Y) // 2, (TZ - vol.Z) // 2
    for z in range(vol.Z):
        for y in range(vol.Y):
            row = vol.X * (y + vol.Y * z)
            for x in range(vol.X):
                if not vol.cells[row + x]:
                    continue
                u, v, w = x + ox, y + oy, z + oz
                if 0 <= u < TX and 0 <= v < TY and 0 <= w < TZ:
                    out.cells[out.idx(u, v, w)] = 1
    return out


def pad(vol, target):
    """Grow the box to the target size, keeping the volume at the origin corner."""
    TX, TY, TZ = target
    if (TX, TY, TZ) == (vol.X, vol.Y, vol.Z):
        return vol

    out = Volume(TX, TY, TZ)
    for z in range(vol.Z):
        for y in range(vol.Y):
            src = vol.X * (y + vol.Y * z)
            dst = TX * (y + TY * z)
            out.cells[dst:dst + vol.X] = vol.cells[src:src + vol.X]
    return out


def symmetrize(vol, sym, mode):
    if sym == 0 or mode == 'Keep as is':
        return vol

    X, Y, Z = vol.X, vol.Y, vol.Z
    maps = _sym_maps(sym, X, Y)
    src = bytes(vol.cells)
    out = bytearray(src)

    for z in range(Z):
        for y in range(Y):
            for x in range(X):
                i = x + X * (y + Y * z)
                if not src[i]:
                    continue
                if mode == 'Union (grow)':
                    for f in maps:
                        u, v = f(x, y)
                        out[u + X * (v + Y * z)] = 1
                else:
                    for f in maps:
                        u, v = f(x, y)
                        if not src[u + X * (v + Y * z)]:
                            out[i] = 0
                            break
    return Volume(X, Y, Z, out)


def is_symmetric(vol, sym):
    if sym == 0:
        return True

    X, Y, Z = vol.X, vol.Y, vol.Z
    if sym == 5 and X != Y:
        return False

    maps = _sym_maps(sym, X, Y)
    cells = vol.cells
    for z in range(Z):
        for y in range(Y):
            for x in range(X):
                if not cells[x + X * (y + Y * z)]:
                    continue
                for f in maps:
                    u, v = f(x, y)
                    if not cells[u + X * (v + Y * z)]:
                        return False
    return True


def open_blueprint_import(parent, dims, sections, symmetry, pal, font='Segoe UI'):
    """Show the import dialog. Returns None, or a dict with key / blocks / resize / name."""
    path = filedialog.askopenfilename(
        parent=parent, title='Import .blueprint as shape',
        filetypes=[('Blueprint', '*.blueprint'), ('JSON', '*.json'), ('All files', '*.*')])
    if not path:
        return None

    try:
        data = load_blueprint(path)
    except Exception as exc:
        messagebox.showerror('Import', f'Could not read the blueprint:\n{exc}', parent=parent)
        return None

    result = {}
    state = {'vol': None, 'resize': False}
    counts = {}
    included = {}

    def index_items():
        counts.clear()
        for item in data['items']:
            counts[item] = counts.get(item, 0) + 1
        included.clear()
        for item in counts:
            included[item] = True

    index_items()

    dlg = tk.Toplevel(parent)
    dlg.title('Import blueprint as shape')
    dlg.configure(bg=pal['bg'])
    dlg.transient(parent)
    dlg.grab_set()
    dlg.geometry('1080x780')
    dlg.minsize(940, 640)

    style = ttk.Style(dlg)
    style.configure('Import.Treeview', background=pal['field'], fieldbackground=pal['field'],
                    foreground=pal['text'], bordercolor=pal['border'], rowheight=20)
    style.configure('Import.Treeview.Heading', background=pal['panel'], foreground=pal['text'],
                    bordercolor=pal['border'], relief='flat')
    style.map('Import.Treeview', background=[('selected', pal['accent'])],
              foreground=[('selected', pal['accent_ink'])])

    info_var = tk.StringVar()
    stats_var = tk.StringVar()
    warn_var = tk.StringVar()
    error_var = tk.StringVar()

    ttk.Label(dlg, textvariable=info_var, style='Muted.TLabel',
              wraplength=1040).pack(anchor='w', padx=10, pady=(10, 4))

    body = ttk.Frame(dlg)
    body.pack(fill='both', expand=True, padx=10, pady=(0, 6))

    left = ttk.Frame(body, width=300)
    left.pack(side='left', fill='y', padx=(0, 10))
    left.pack_propagate(False)

    right = ttk.Frame(body)
    right.pack(side='left', fill='both', expand=True)

    up_var = tk.StringVar(value='+Y (game up)')
    rot_var = tk.StringVar(value='0°')
    mirror_var = tk.BooleanVar(value=False)
    extract_var = tk.StringVar(value='All blocks')
    size_var = tk.StringVar(value='Use blueprint size')
    rule_var = tk.StringVar(value='Half filled')
    sym_var = tk.StringVar(value='Union (grow)')

    def rebuild(*_):
        dlg.configure(cursor='watch')
        dlg.update_idletasks()
        try:
            points = [p for p, item in zip(data['positions'], data['items']) if included.get(item, True)]
            if not points:
                raise ValueError('Every block type is excluded — enable at least one.')

            points = orient(points, up_var.get(), int(rot_var.get()[:-1]) // 90, mirror_var.get())
            vol = volume_from_points(points)
            source_box = (vol.X, vol.Y, vol.Z)

            mode = extract_var.get()
            if mode == 'Outer shell only':
                vol = shell(vol)
            elif mode == 'Solid (fill interior)':
                vol = solid(vol)

            size_mode = size_var.get()
            if size_mode == 'Fit to current box':
                vol = fit(vol, dims, rule_var.get())
                resize = False
            elif size_mode == 'Center in current box':
                vol = place(vol, dims)
                resize = False
            else:
                resize = True

            if resize:
                tx, ty, tz = max(2, vol.X), max(2, vol.Y), max(2, vol.Z)
                if symmetry == 5:
                    tx = ty = max(tx, ty)
                vol = pad(vol, (tx, ty, tz))

            if vol.X * vol.Y * vol.Z > MAX_CELLS:
                raise ValueError(f'The resulting volume is {vol.X}×{vol.Y}×{vol.Z} '
                                 f'({vol.X * vol.Y * vol.Z:,} cells). The limit is {MAX_CELLS:,}. '
                                 'Use "Fit to current box" with a smaller box.')

            vol = symmetrize(vol, symmetry, sym_var.get())
            kept = vol.count()
            if not kept:
                raise ValueError('Nothing is left. Try "Union (grow)" symmetry or another extract mode.')

            state['vol'] = vol
            state['resize'] = resize
            error_var.set('')

            top = vol.top_count()
            stats_var.set(f'Source blocks: {len(points):,}   ·   source box: '
                          f'{source_box[0]}×{source_box[1]}×{source_box[2]}\n'
                          f'Volume: {vol.X}×{vol.Y}×{vol.Z}   ·   kept cells: {kept:,} '
                          f'({100.0 * kept / (vol.X * vol.Y * vol.Z):.1f}% filled)')
            warn_var.set(f'Top layer: {top:,} cells'
                         + ('  — fewer than the number of sections!' if top < sections else ''))

            draw_preview(vol)
            apply_btn.configure(state='normal')
        except Exception as exc:
            state['vol'] = None
            stats_var.set('')
            warn_var.set('')
            error_var.set(str(exc))
            draw_preview(None)
            apply_btn.configure(state='disabled')
        finally:
            dlg.configure(cursor='')

    def draw_preview(vol):
        preview.delete('all')
        width = max(preview.winfo_width(), 420)

        if vol is None:
            preview.create_text(16, 16, anchor='nw', text='No preview',
                                fill=pal['faint'], font=(font, 10))
            preview.configure(scrollregion=(0, 0, width, 200))
            return

        runs = []
        for z in range(vol.Z):
            for y in range(vol.Y):
                row = vol.X * (y + vol.Y * z)
                x = 0
                while x < vol.X:
                    if not vol.cells[row + x]:
                        x += 1
                        continue
                    end = x
                    while end + 1 < vol.X and vol.cells[row + end + 1]:
                        end += 1
                    runs.append((z, y, x, end))
                    x = end + 1

        cell = max(2, min(8, 300 // max(vol.X, vol.Y)))
        tw, th = cell * vol.X, cell * vol.Y
        gap = 16
        per_row = max(1, (width - 20) // (tw + gap))

        if len(runs) > PREVIEW_RUN_LIMIT:
            pitch = 26
            for z in range(vol.Z):
                filled = sum(vol.cells[z * vol.X * vol.Y:(z + 1) * vol.X * vol.Y])
                ratio = filled / max(1, vol.X * vol.Y)
                y0 = 12 + z * pitch
                preview.create_text(14, y0 + 8, anchor='w', text=f'L{z + 1}',
                                    fill=pal['muted'], font=(font, 8))
                preview.create_rectangle(52, y0, 52 + 300, y0 + 14,
                                         fill=pal['field'], outline=pal['border'])
                preview.create_rectangle(52, y0, 52 + 300 * ratio, y0 + 14,
                                         fill=pal['accent'], outline='')
            preview.configure(scrollregion=(0, 0, width, 12 + vol.Z * pitch))
            return

        for z in range(vol.Z):
            row_index, col_index = divmod(z, per_row)
            ox = 12 + col_index * (tw + gap)
            oy = 12 + row_index * (th + gap + 12)
            preview.create_rectangle(ox - 2, oy - 2, ox + tw + 2, oy + th + 2,
                                     fill=pal['surface'], outline=pal['border'])
            preview.create_text(ox + tw / 2, oy + th + 8, text=f'L{z + 1}',
                                fill=pal['muted'], font=(font, 8))

        for z, y, x0, x1 in runs:
            row_index, col_index = divmod(z, per_row)
            ox = 12 + col_index * (tw + gap)
            oy = 12 + row_index * (th + gap + 12)
            preview.create_rectangle(ox + x0 * cell, oy + y * cell,
                                     ox + (x1 + 1) * cell - 1, oy + (y + 1) * cell - 1,
                                     fill=pal['accent'], outline='')

        rows = (vol.Z + per_row - 1) // per_row
        preview.configure(scrollregion=(0, 0, width, 12 + rows * (th + gap + 12)))

    def apply(*_):
        vol = state['vol']
        if vol is None:
            return
        if not is_symmetric(vol, symmetry):
            messagebox.showerror('Import', 'The shape is not symmetric for the selected symmetry mode. '
                                 'Use "Union (grow)" or "Intersection (shrink)".', parent=dlg)
            return
        result.update({'key': (vol.X, vol.Y, vol.Z), 'blocks': bytes(vol.cells),
                       'resize': state['resize'], 'name': data['name']})
        dlg.destroy()

    def choose_file():
        nonlocal data
        other = filedialog.askopenfilename(
            parent=dlg, title='Import .blueprint as shape',
            filetypes=[('Blueprint', '*.blueprint'), ('JSON', '*.json'), ('All files', '*.*')])
        if not other:
            return
        try:
            data = load_blueprint(other)
        except Exception as exc:
            messagebox.showerror('Import', f'Could not read the blueprint:\n{exc}', parent=dlg)
            return
        index_items()
        fill_tree()
        update_info()
        rebuild()

    def update_info():
        note = (f'   ·   {data["subobjects"]} sub-object(s) ignored (turrets / spinners)'
                if data['subobjects'] else '')
        info_var.set(f'{data["name"]}   ·   {len(data["positions"]):,} blocks read'
                     f'   ·   {len(counts)} block types{note}')

    def fill_tree():
        tree.delete(*tree.get_children())
        for item, amount in sorted(counts.items(), key=lambda kv: -kv[1]):
            tree.insert('', 'end', iid=str(item), text=str(item),
                        values=(f'{amount:,}', 'yes' if included[item] else 'no'))

    def toggle_row(event):
        row = tree.identify_row(event.y)
        if not row:
            return
        item = int(row)
        included[item] = not included[item]
        tree.set(row, 'use', 'yes' if included[item] else 'no')
        rebuild()

    def set_all(value):
        for item in included:
            included[item] = value
        fill_tree()
        rebuild()

    orient_frame = ttk.LabelFrame(left, text='Orientation', padding=6)
    orient_frame.pack(fill='x', pady=(0, 8))
    ttk.Label(orient_frame, text='Up axis').pack(anchor='w')
    ttk.Combobox(orient_frame, textvariable=up_var, values=list(UP_MAPS),
                 state='readonly', width=18).pack(fill='x')
    ttk.Label(orient_frame, text='Rotate around up axis').pack(anchor='w', pady=(6, 0))
    ttk.Combobox(orient_frame, textvariable=rot_var, values=['0°', '90°', '180°', '270°'],
                 state='readonly', width=18).pack(fill='x')
    ttk.Checkbutton(orient_frame, text='Mirror horizontally',
                    variable=mirror_var).pack(anchor='w', pady=(6, 0))

    shape_frame = ttk.LabelFrame(left, text='Volume extraction', padding=6)
    shape_frame.pack(fill='x', pady=(0, 8))
    ttk.Combobox(shape_frame, textvariable=extract_var,
                 values=['All blocks', 'Outer shell only', 'Solid (fill interior)'],
                 state='readonly', width=24).pack(fill='x')
    ttk.Label(shape_frame, text='Size').pack(anchor='w', pady=(6, 0))
    ttk.Combobox(shape_frame, textvariable=size_var,
                 values=['Use blueprint size', 'Fit to current box', 'Center in current box'],
                 state='readonly', width=24).pack(fill='x')
    ttk.Label(shape_frame, text='Downscale rule').pack(anchor='w', pady=(6, 0))
    ttk.Combobox(shape_frame, textvariable=rule_var,
                 values=['Any block', 'Half filled', 'Fully filled'],
                 state='readonly', width=24).pack(fill='x')
    ttk.Label(shape_frame, text='Symmetry repair').pack(anchor='w', pady=(6, 0))
    sym_box = ttk.Combobox(shape_frame, textvariable=sym_var,
                           values=['Union (grow)', 'Intersection (shrink)', 'Keep as is'],
                           state='readonly', width=24)
    sym_box.pack(fill='x')
    if symmetry == 0:
        sym_box.configure(state='disabled')

    filter_frame = ttk.LabelFrame(left, text='Block types (click to toggle)', padding=6)
    filter_frame.pack(fill='both', expand=True, pady=(0, 8))
    tree = ttk.Treeview(filter_frame, columns=('count', 'use'), height=8, style='Import.Treeview')
    tree.heading('#0', text='Item ID')
    tree.heading('count', text='Blocks')
    tree.heading('use', text='Use')
    tree.column('#0', width=90, anchor='w')
    tree.column('count', width=80, anchor='e')
    tree.column('use', width=50, anchor='center')
    tree_scroll = ttk.Scrollbar(filter_frame, orient='vertical', command=tree.yview)
    tree.configure(yscrollcommand=tree_scroll.set)
    tree.pack(side='left', fill='both', expand=True)
    tree_scroll.pack(side='left', fill='y')
    tree.bind('<Button-1>', toggle_row)

    filter_buttons = ttk.Frame(left)
    filter_buttons.pack(fill='x', pady=(0, 8))
    ttk.Button(filter_buttons, text='All types', style='Tool.TButton',
               command=lambda: set_all(True)).pack(side='left', expand=True, fill='x', padx=(0, 3))
    ttk.Button(filter_buttons, text='None', style='Tool.TButton',
               command=lambda: set_all(False)).pack(side='left', expand=True, fill='x', padx=(3, 0))

    ttk.Label(right, textvariable=stats_var, style='Stat.TLabel', wraplength=700).pack(anchor='w')
    ttk.Label(right, textvariable=warn_var, style='Warn.TLabel', wraplength=700).pack(anchor='w', pady=(2, 6))
    ttk.Label(right, textvariable=error_var, foreground=pal['red'],
              background=pal['bg'], wraplength=700).pack(anchor='w')

    preview_frame = ttk.Frame(right)
    preview_frame.pack(fill='both', expand=True, pady=(6, 0))
    preview = tk.Canvas(preview_frame, background=pal['canvas'], highlightthickness=0)
    preview_scroll = ttk.Scrollbar(preview_frame, orient='vertical', command=preview.yview)
    preview.configure(yscrollcommand=preview_scroll.set)
    preview.grid(row=0, column=0, sticky='nsew')
    preview_scroll.grid(row=0, column=1, sticky='ns')
    preview_frame.rowconfigure(0, weight=1)
    preview_frame.columnconfigure(0, weight=1)

    bottom = ttk.Frame(dlg, padding=(10, 6))
    bottom.pack(fill='x', side='bottom')
    ttk.Label(bottom, text='The imported blocks become the Custom shape — you can still edit them in the shape editor.',
              style='Hint.TLabel').pack(side='left')
    apply_btn = ttk.Button(bottom, text='Use as shape', style='Accent.TButton', command=apply)
    apply_btn.pack(side='right')
    ttk.Button(bottom, text='Cancel', style='Ghost.TButton', command=dlg.destroy).pack(side='right', padx=6)
    ttk.Button(bottom, text='Choose another file…', style='Ghost.TButton',
               command=choose_file).pack(side='right', padx=6)

    for var in (up_var, rot_var, extract_var, size_var, rule_var, sym_var):
        var.trace_add('write', rebuild)
    mirror_var.trace_add('write', rebuild)

    preview.bind('<Configure>', lambda _e: draw_preview(state['vol']))
    dlg.bind('<Control-Return>', apply)
    dlg.bind('<Escape>', lambda _e: dlg.destroy())
    dlg.protocol('WM_DELETE_WINDOW', dlg.destroy)

    fill_tree()
    update_info()
    rebuild()
    dlg.wait_window()
    return result or None