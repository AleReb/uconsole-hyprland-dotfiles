"""Estimación de reserva útil de las dos 21700 hasta el límite medido."""
import csv
import json
import os
from pathlib import Path
import statistics
import time


def state_dir():
    return Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state'))) / 'uconsole-battery'


def used_energy(root, voltage, current):
    """Reintegrar la descarga continua actual; no conservar saldos entre arranques."""
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    rows = []
    for path in sorted(root.glob('sensors-*.csv')):
        with path.open() as handle:
            for row in csv.DictReader(handle):
                try:
                    if row['boot_id'] == boot:
                        rows.append((int(row['epoch']), row['status'], int(row['capacity_pct']),
                                     int(row['voltage_uv']) / 1e6, int(row['current_ua']) / 1e6))
                except (KeyError, TypeError, ValueError):
                    continue
    rows.sort()
    if not rows or rows[-1][1] != 'Discharging':
        return None
    start = len(rows) - 1
    while start > 0 and rows[start - 1][1] == 'Discharging':
        start -= 1
    rows = rows[start:]
    # Inicio alto observado. No deducir una carga completa de un 100 % AXP aislado.
    first = rows[0]
    if first[2] < 95 or first[3] < 3.95 or first[4] >= 0:
        return None
    now = time.time()
    if now < rows[-1][0] or now - rows[-1][0] > 180:
        return None
    rows.append((now, 'Discharging', None, voltage / 1e6, current / 1e6))
    energy = 0.0
    for a,b in zip(rows, rows[1:]):
        dt = b[0] - a[0]
        if dt < 0 or dt > 180 or a[4] > 0 or b[4] > 0:
            return None
        energy += (-a[3]*a[4] - b[3]*b[4]) / 2 * dt / 3600
    recent = [-r[3]*r[4] for r in rows if now-r[0] <= 300 and r[4] < 0]
    watts = statistics.mean(recent) if recent else -voltage*current/1e12
    return energy, watts, (now-first[0])/60


def estimate(voltage, current, status):
    if status != 'Discharging' or voltage is None or current is None or voltage <= 0 or current >= 0:
        return None
    root = state_dir()
    try:
        data = json.loads((root/'discharge-voltage-reference.json').read_text())
        if data.get('pack_id') != '2x21700-6500':
            return None
        budget = float(data['usable_wh'])
        if budget <= 0:
            return None
        integrated = used_energy(root, voltage, current)
        watts = -voltage*current/1e12
        if integrated is not None:
            used, watts, elapsed = integrated
            remaining = max(0.0, budget-used)
            method = 'Energía integrada desde inicio alto de esta descarga; referencia inicial aproximada.'
        else:
            v, i = voltage/1e6, current/1e6
            points = [p for p in data['points'] if abs(p[1]-i) <= 0.6]
            if len(points) < 3:
                return None
            if not min(p[0] for p in points) <= v <= max(p[0] for p in points):
                return None  # Fuera de rango no equivale a 0 % ni a 100 %.
            else:
                points = [p for p in points if abs(p[0]-v) <= 0.05]
                points.sort(key=lambda p:abs(p[0]-v)+0.04*abs(p[1]-i))
                if len(points) < 3:
                    return None
                remaining = statistics.median(p[2] for p in points[:5])
            method = 'Curva medida de voltaje y corriente; extremos limitados al rango útil observado.'
            used, elapsed = None, None
        remaining = min(budget,max(0.0,remaining))
        pct = remaining/budget*100
        if watts < 0.2:
            return None
        minutes = max(0,round(remaining/watts*60/5)*5)
        return {'pct':round(pct), 'remaining_wh':remaining, 'budget_wh':budget,
                'used_wh':used, 'elapsed_minutes':elapsed, 'watts':watts,
                'minutes':minutes, 'duration':f'~{minutes//60}:{minutes%60:02d}', 'method':method}
    except (OSError, ValueError, TypeError, KeyError):
        return None
