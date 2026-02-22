"""
NACA0012 Cp distribution plot — SA (left) vs SST (right)
Reads SU2 surface_flow.csv, computes Cp from conserved variables.
"""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import csv
import os

# ── Flow conditions ──────────────────────────────────────────────────
gamma = 1.4
R_gas = 287.058        # J/(kg·K)
T_inf = 300.0          # K
M_inf = 0.15
a_inf = np.sqrt(gamma * R_gas * T_inf)   # speed of sound
V_inf = M_inf * a_inf                     # freestream velocity
q_inf = 2884.257161                       # dynamic pressure (from RefForce, ref_area=1)
rho_inf = 2.0 * q_inf / V_inf**2
p_inf = rho_inf * R_gas * T_inf

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hpc_results', 'naca0012')


def read_surface(case_dir):
    """Read SU2 surface_flow.csv -> x, y, Cp arrays."""
    path = os.path.join(BASE, case_dir, 'surface_flow.csv')
    x, y, cp = [], [], []
    with open(path, 'r') as f:
        reader = csv.reader(f)
        header = [h.strip().strip('"') for h in next(reader)]
        ix = header.index('x')
        iy = header.index('y')
        irho = header.index('Density')
        imx = header.index('Momentum_x')
        imy = header.index('Momentum_y')
        ie = header.index('Energy')
        for row in reader:
            xi = float(row[ix])
            yi = float(row[iy])
            rho = float(row[irho])
            mx = float(row[imx])
            my = float(row[imy])
            E = float(row[ie])
            # pressure from energy equation
            p = (gamma - 1.0) * (E - 0.5 * (mx**2 + my**2) / rho)
            Cp = (p - p_inf) / q_inf
            x.append(xi)
            y.append(yi)
            cp.append(Cp)
    return np.array(x), np.array(y), np.array(cp)


def read_clcd(case_dir):
    """Read final CL, CD from history.csv."""
    path = os.path.join(BASE, case_dir, 'history.csv')
    with open(path, 'r') as f:
        header = [h.strip().strip('"') for h in f.readline().split(',')]
        icd = header.index('CD')
        icl = header.index('CL')
        for line in f:
            pass  # seek to last line
        vals = line.split(',')
        return float(vals[icl]), float(vals[icd])


def sort_by_surface(x, y, cp):
    """Split into upper/lower surfaces, sorted by x."""
    upper = y >= 0
    lower = ~upper
    idx_u = np.argsort(x[upper])
    idx_l = np.argsort(x[lower])
    return (x[upper][idx_u], cp[upper][idx_u],
            x[lower][idx_l], cp[lower][idx_l])


# ── Case definitions ─────────────────────────────────────────────────
sa_cases = [
    ('sa_default',  'SA default',  '0.65',    2.0, '-',   1),
    ('sa_random1',  'SA random 1', '#d62728', 1.4, '-',   5),
    ('sa_random2',  'SA random 2', '#ff7f7f', 1.4, '-',   4),
    ('sa_random3',  'SA random 3', '#8b0000', 1.4, '-',   3),
]
sst_cases = [
    ('sst_default',  'SST default',  '0.65',    2.0, '-',   1),
    ('sst_random1',  'SST random 1', '#1f77b4', 1.4, '-',   5),
    ('sst_random2',  'SST random 2', '#6baed6', 1.4, '-',   4),
    ('sst_random3',  'SST random 3', '#08306b', 1.4, '-',   3),
]

# ── Plot ─────────────────────────────────────────────────────────────
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5), sharey=True)

for ax, cases, title in [(ax1, sa_cases, 'SA Model'), (ax2, sst_cases, 'SST Model')]:
    for case_dir, label, color, lw, ls, zo in cases:
        x, y, cp = read_surface(case_dir)
        cl, cd = read_clcd(case_dir)
        xu, cpu, xl, cpl = sort_by_surface(x, y, cp)
        lbl = f"{label}  (CL={cl:.4f}, CD={cd:.5f})"
        # upper surface: solid, lower surface: dashed
        ax.plot(xu, cpu, color=color, lw=lw, ls='-',  zorder=zo, label=lbl)
        ax.plot(xl, cpl, color=color, lw=lw, ls='--', zorder=zo)

    ax.set_xlabel('x/c', fontsize=12)
    ax.set_title(title, fontsize=13, fontweight='bold')
    ax.set_xlim(-0.02, 1.02)
    ax.invert_yaxis()  # Cp convention: suction (negative Cp) at top
    ax.legend(fontsize=8, loc='lower right', framealpha=0.9)
    ax.grid(True, alpha=0.3)

ax1.set_ylabel(r'$C_p$', fontsize=12)

fig.suptitle(r'NACA 0012   $M$=0.15, $\alpha$=10$\degree$, $Re$=6$\times10^6$',
             fontsize=14, y=0.98)
plt.tight_layout()

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hpc_results', 'naca0012_cp.png')
plt.savefig(out, dpi=200, bbox_inches='tight')
print(f"Saved: {out}")
