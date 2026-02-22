"""
RAE2822 Cp distribution plot — SA (left) vs SST (right)
Reads SU2 surface_flow.csv, computes Cp from conserved variables.
"""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import csv
import os

# ── Flow conditions (RAE2822 Case 9) ────────────────────────────────
gamma = 1.4
R_gas = 287.058
T_inf = 288.15
M_inf = 0.729
a_inf = np.sqrt(gamma * R_gas * T_inf)
V_inf = M_inf * a_inf
# q_inf from RefForce in history (ref_area=1)
q_inf = 14426.18948
rho_inf = 2.0 * q_inf / V_inf**2
p_inf = rho_inf * R_gas * T_inf

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hpc_results', 'rae2822')


def read_surface(case_dir):
    """Read SU2 surface_flow.csv -> PointID-sorted (pid, x, y, Cp) arrays."""
    path = os.path.join(BASE, case_dir, 'surface_flow.csv')
    data = []
    with open(path, 'r') as f:
        reader = csv.reader(f)
        header = [h.strip().strip('"') for h in next(reader)]
        ipid = header.index('PointID')
        ix = header.index('x')
        iy = header.index('y')
        irho = header.index('Density')
        imx = header.index('Momentum_x')
        imy = header.index('Momentum_y')
        ie = header.index('Energy')
        for row in reader:
            pid = int(float(row[ipid]))
            xi = float(row[ix])
            yi = float(row[iy])
            rho = float(row[irho])
            mx = float(row[imx])
            my = float(row[imy])
            E = float(row[ie])
            p = (gamma - 1.0) * (E - 0.5 * (mx**2 + my**2) / rho)
            Cp = (p - p_inf) / q_inf
            data.append((pid, xi, yi, Cp))
    # Sort by PointID to get natural boundary traversal
    data.sort(key=lambda d: d[0])
    pid = np.array([d[0] for d in data])
    x = np.array([d[1] for d in data])
    y = np.array([d[2] for d in data])
    cp = np.array([d[3] for d in data])
    return pid, x, y, cp


def read_clcd(case_dir):
    path = os.path.join(BASE, case_dir, 'history.csv')
    with open(path, 'r') as f:
        header = [h.strip().strip('"') for h in f.readline().split(',')]
        icd = header.index('CD')
        icl = header.index('CL')
        for line in f:
            pass
        vals = line.split(',')
        return float(vals[icl]), float(vals[icd])


def split_surface(x, y, cp):
    """Split into upper/lower using LE (min-x) as pivot in PointID order."""
    le_idx = np.argmin(x)
    # lower: index 0..le_idx (TE -> LE), sort by x ascending
    xl, cpl = x[:le_idx+1], cp[:le_idx+1]
    idx_l = np.argsort(xl)
    # upper: index le_idx..end (LE -> TE), already ascending in x
    xu, cpu = x[le_idx:], cp[le_idx:]
    idx_u = np.argsort(xu)
    return xu[idx_u], cpu[idx_u], xl[idx_l], cpl[idx_l]


# ── Case definitions ─────────────────────────────────────────────────
sa_cases = [
    ('sa_default',  'SA default',  '0.65',    2.0, 1),
    ('sa_random1',  'SA random 1', '#d62728', 1.4, 5),
    ('sa_random2',  'SA random 2', '#ff7f7f', 1.4, 4),
    ('sa_random3',  'SA random 3', '#8b0000', 1.4, 3),
]
sst_cases = [
    ('sst_default',  'SST default',  '0.65',    2.0, 1),
    ('sst_random1',  'SST random 1', '#1f77b4', 1.4, 5),
    ('sst_random2',  'SST random 2', '#6baed6', 1.4, 4),
    ('sst_random3',  'SST random 3', '#08306b', 1.4, 3),
]

# ── Plot ─────────────────────────────────────────────────────────────
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5), sharey=True)

for ax, cases, title in [(ax1, sa_cases, 'SA Model'), (ax2, sst_cases, 'SST Model')]:
    for case_dir, label, color, lw, zo in cases:
        pid, x, y, cp = read_surface(case_dir)
        cl, cd = read_clcd(case_dir)
        xu, cpu, xl, cpl = split_surface(x, y, cp)
        lbl = f"{label}  (CL={cl:.4f}, CD={cd:.5f})"
        ax.plot(xu, cpu, color=color, lw=lw, ls='-',  zorder=zo, label=lbl)
        ax.plot(xl, cpl, color=color, lw=lw, ls='--', zorder=zo)

    ax.set_xlabel('x/c', fontsize=12)
    ax.set_title(title, fontsize=13, fontweight='bold')
    ax.set_xlim(-0.02, 1.02)
    ax.invert_yaxis()
    ax.legend(fontsize=8, loc='lower right', framealpha=0.9)
    ax.grid(True, alpha=0.3)

ax1.set_ylabel(r'$C_p$', fontsize=12)

fig.suptitle(r'RAE 2822   $M$=0.729, $\alpha$=2.31$\degree$, $Re$=6.5$\times10^6$',
             fontsize=14, y=0.98)
plt.tight_layout()

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hpc_results', 'rae2822_cp.png')
plt.savefig(out, dpi=200, bbox_inches='tight')
print(f"Saved: {out}")
