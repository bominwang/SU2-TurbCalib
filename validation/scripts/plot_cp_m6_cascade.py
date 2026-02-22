"""
ONERA M6 cascade Cp plots — SA and SST (separate images)
Reads SU2 surface_flow.csv, computes Cp from conserved variables.
Experimental data from AGARD AR-138 Test 2308.
"""
import sys
import os
import csv

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Add exp directory to path for m6_exp_data
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'exp'))
from m6_exp_data import load_m6_exp_data, NOMINAL_YB

# ── Flow conditions (ONERA M6, FREESTREAM_VEL_EQ_ONE non-dim) ────────
gamma = 1.4
M_inf = 0.8395
p_inf_nd = 1.0 / (gamma * M_inf**2)   # freestream pressure (non-dim)
q_inf_nd = 0.5                         # dynamic pressure (non-dim)

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    '..', 'hpc_results', 'oneram6')


# ── Data I/O ──────────────────────────────────────────────────────────

def read_surface(case_dir):
    """Read SU2 surface_flow.csv -> (x, y, z, cp) arrays."""
    path = os.path.join(BASE, case_dir, 'surface_flow.csv')
    x, y, z, cp = [], [], [], []
    with open(path, 'r') as f:
        reader = csv.reader(f)
        header = [h.strip().strip('"') for h in next(reader)]
        ix = header.index('x')
        iy = header.index('y')
        iz = header.index('z')
        irho = header.index('Density')
        imx = header.index('Momentum_x')
        imy = header.index('Momentum_y')
        imz = header.index('Momentum_z')
        ie = header.index('Energy')
        for row in reader:
            xi = float(row[ix]); yi = float(row[iy]); zi = float(row[iz])
            rho = float(row[irho])
            mx = float(row[imx]); my = float(row[imy]); mz = float(row[imz])
            E = float(row[ie])
            p = (gamma - 1.0) * (E - 0.5 * (mx**2 + my**2 + mz**2) / rho)
            Cp = (p - p_inf_nd) / q_inf_nd
            x.append(xi); y.append(yi); z.append(zi); cp.append(Cp)
    return np.array(x), np.array(y), np.array(z), np.array(cp)


def read_clcd(case_dir):
    """Read final CL, CD from history.csv."""
    path = os.path.join(BASE, case_dir, 'history.csv')
    with open(path, 'r') as f:
        header = [h.strip().strip('"') for h in f.readline().split(',')]
        icd = header.index('CD')
        icl = header.index('CL')
        for line in f:
            pass
        vals = line.split(',')
        return float(vals[icl]), float(vals[icd])


# ── Section extraction ────────────────────────────────────────────────

def _bin_average(xc_raw, cp_raw, n_bins=80):
    """Reduce scatter via binned averaging along normalised chord."""
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    xc_out, cp_out = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (xc_raw >= lo) & (xc_raw < hi)
        if mask.any():
            xc_out.append(0.5 * (lo + hi))
            cp_out.append(np.mean(cp_raw[mask]))
    return np.array(xc_out), np.array(cp_out)


def extract_section(x, y, z, cp, y_target, tol, n_bins=80):
    """Extract Cp at a spanwise station y = y_target ± tol.

    Returns (xc_upper, cp_upper, xc_lower, cp_lower) or None.
    """
    mask = np.abs(y - y_target) < tol
    if mask.sum() < 6:
        return None

    xs, zs, cps = x[mask], z[mask], cp[mask]

    # Weighted leading / trailing edge
    dy = np.abs(y[mask] - y_target) + 1e-12
    w = 1.0 / dy
    w /= w.sum()

    pct5 = np.percentile(xs, 5)
    pct95 = np.percentile(xs, 95)
    le_mask = xs < pct5
    te_mask = xs > pct95
    x_le = np.average(xs[le_mask], weights=w[le_mask]) if le_mask.sum() > 0 else xs.min()
    x_te = np.average(xs[te_mask], weights=w[te_mask]) if te_mask.sum() > 0 else xs.max()
    chord = x_te - x_le
    if chord < 1e-6:
        return None

    xc = (xs - x_le) / chord

    # Upper / lower separation via z-coordinate
    le_pts = xc < 0.05
    z_ref = np.mean(zs[le_pts]) if le_pts.sum() >= 3 else np.mean(zs)
    upper = zs > z_ref
    lower = ~upper

    if upper.sum() < 3 or lower.sum() < 3:
        return None

    xc_u, cp_u = _bin_average(xc[upper], cps[upper], n_bins)
    xc_l, cp_l = _bin_average(xc[lower], cps[lower], n_bins)
    return xc_u, cp_u, xc_l, cp_l


# ── Cascade plot ──────────────────────────────────────────────────────

def plot_cascade(exp, all_cfd, case_labels, case_colors, case_lws,
                 title, save_path):
    """Render cascade Cp comparison.

    Parameters
    ----------
    exp : M6ExpData
    all_cfd : list of list-of-section-tuples, one per case
    case_labels : list of str
    case_colors : list of color
    case_lws : list of float
    title : str
    save_path : str
    """
    n = 7  # sections
    fig, ax = plt.subplots(figsize=(8, 12))

    for draw_idx in range(n):
        layer = n - 1 - draw_idx          # visual stacking order
        sec_id = layer + 1                 # 1-based section ID
        y_off = layer * 1.8
        x_off = (n - 1 - layer) * 0.04
        z = draw_idx * 5

        # ── Masking card (white occluder) ──
        pad = 0.03
        card_x = [-pad + x_off, 1 + pad + x_off,
                  1 + pad + x_off, -pad + x_off]
        card_y = [y_off - 1.0, y_off - 1.0,
                  y_off + 1.6, y_off + 1.6]
        ax.fill(card_x, card_y, color='white', zorder=z, clip_on=False)
        ax.plot([card_x[0], card_x[1]], [card_y[0], card_y[1]],
                color='#e8e8e8', lw=0.8, zorder=z + 0.3)

        # ── Cp = 0 reference line ──
        ax.plot([0 + x_off, 1 + x_off], [y_off, y_off],
                color='#d8d8d8', lw=0.6, zorder=z + 0.5)

        # ── CFD curves ──
        for case_i, cfd_sections in enumerate(all_cfd):
            sec = cfd_sections[layer]
            if sec is None:
                continue
            xc_u, cp_u, xc_l, cp_l = sec
            ax.plot(xc_u + x_off, -cp_u + y_off,
                    color=case_colors[case_i], lw=case_lws[case_i],
                    zorder=z + 1.5 + case_i * 0.1)
            ax.plot(xc_l + x_off, -cp_l + y_off,
                    color=case_colors[case_i], lw=case_lws[case_i],
                    zorder=z + 1.5 + case_i * 0.1)

        # ── Experimental data ──
        try:
            exp_sec = exp[sec_id]
        except KeyError:
            exp_sec = None
        if exp_sec is not None:
            ax.plot(exp_sec.x_upper + x_off, -exp_sec.cp_upper + y_off,
                    color='#999999', ls='--', lw=1.0, zorder=z + 2)
            ax.scatter(exp_sec.x_upper + x_off, -exp_sec.cp_upper + y_off,
                       s=18, facecolors='none', edgecolors='#999999',
                       linewidths=0.8, zorder=z + 3)
            ax.plot(exp_sec.x_lower + x_off, -exp_sec.cp_lower + y_off,
                    color='#999999', ls='--', lw=1.0, zorder=z + 2)
            ax.scatter(exp_sec.x_lower + x_off, -exp_sec.cp_lower + y_off,
                       s=18, facecolors='none', edgecolors='#999999',
                       linewidths=0.8, zorder=z + 3)

        # ── y/b label ──
        yb_val = NOMINAL_YB.get(sec_id, 0.0)
        ax.text(-0.07 + x_off, y_off, f'{yb_val:.2f}',
                fontsize=9, fontweight='bold', ha='right', va='center',
                zorder=z + 4)

    # ── Cp scale (right side) ──
    total_shift = (n - 1) * 0.04
    x_tick = 1.06 + total_shift
    base_y = 0.0
    for cp_val in [-1.0, -0.5, 0.0, 0.5]:
        yp = -cp_val + base_y
        ax.plot([x_tick - 0.01, x_tick + 0.01], [yp, yp],
                color='0.4', lw=0.8, zorder=40, clip_on=False)
        ax.text(x_tick + 0.03, yp, f'{cp_val:.1f}',
                fontsize=7, va='center', color='0.4', zorder=40)
    ax.annotate('', xy=(x_tick, -(-1.0) + base_y),
                xytext=(x_tick, -(0.5) + base_y),
                arrowprops=dict(arrowstyle='->', color='0.4', lw=0.8),
                zorder=40)
    ax.text(x_tick + 0.08, 0.25 + base_y, r'$-C_p$',
            fontsize=9, rotation=90, va='center', color='0.4', zorder=40)

    # ── Spanwise connector lines (LE) ──
    for i in range(n - 1):
        layer_lo = i
        layer_hi = i + 1
        y0 = layer_lo * 1.8
        y1 = layer_hi * 1.8
        x0 = (n - 1 - layer_lo) * 0.04
        x1 = (n - 1 - layer_hi) * 0.04
        ax.plot([0 + x0, 0 + x1], [y0, y1],
                color='#c0c0c0', ls='--', lw=0.5, zorder=1)

    # ── Legend ──
    from matplotlib.lines import Line2D
    handles = [
        Line2D([0], [0], color='#999999', ls='--', lw=1.0,
               marker='o', markersize=4, markerfacecolor='none',
               markeredgecolor='#999999', label='Exp (Test 2308)'),
    ]
    for i, (lbl, clr, lw) in enumerate(
            zip(case_labels, case_colors, case_lws)):
        handles.append(
            Line2D([0], [0], color=clr, lw=lw, label=lbl))
    ax.legend(handles=handles, fontsize=7.5, loc='lower left',
              framealpha=0.9, borderpad=0.8)

    # ── Axes ──
    ax.set_xlabel(r'$X\,/\,L$', fontsize=11)
    ax.set_xlim(-0.18, 1.28 + total_shift)
    ax.set_ylim(-1.5, (n - 1) * 1.8 + 2.0)
    ax.set_yticks([])
    for sp in ['top', 'right', 'left']:
        ax.spines[sp].set_visible(False)
    ax.spines['bottom'].set_bounds(0, 1 + total_shift)

    ax.set_title(title, fontsize=13, fontweight='bold', pad=12)

    plt.tight_layout()
    plt.savefig(save_path, dpi=200, bbox_inches='tight')
    print(f'Saved: {save_path}')
    plt.close()


# ── Main ──────────────────────────────────────────────────────────────

if __name__ == '__main__':
    # Load experimental data
    exp = load_m6_exp_data()

    # Target spanwise stations (AGARD)
    eta_targets = [0.20, 0.44, 0.65, 0.80, 0.90, 0.95, 0.99]

    # Case definitions:  (dir, label, color, linewidth)
    sa_cases = [
        ('sa_default',  'SA default',  '#cc0000', 1.8),
        ('sa_random1',  'SA random 1', '#ff6347', 1.2),
        ('sa_random2',  'SA random 2', '#8b0000', 1.2),
        ('sa_random3',  'SA random 3', '#ff9999', 1.2),
    ]
    sst_cases = [
        ('sst_default',  'SST default',  '#1f77b4', 1.8),
        ('sst_random1',  'SST random 1', '#6baed6', 1.2),
        ('sst_random2',  'SST random 2', '#08306b', 1.2),
        ('sst_random3',  'SST random 3', '#9ecae1', 1.2),
    ]

    for cases, model_name in [(sa_cases, 'SA'), (sst_cases, 'SST')]:
        all_cfd = []
        labels, colors, lws = [], [], []
        for case_dir, label, color, lw in cases:
            x, y, z, cp = read_surface(case_dir)
            b = np.max(y)

            sections = []
            for eta in eta_targets:
                y_target = eta * b
                # Adaptive tolerance: wider for sparser inboard, tighter near tip
                tol = 0.03 * b if eta < 0.90 else 0.015 * b
                sec = extract_section(x, y, z, cp, y_target, tol)
                if sec is None:
                    # Retry with wider tolerance
                    sec = extract_section(x, y, z, cp, y_target, tol * 3)
                if sec is None:
                    print(f'  WARNING: {case_dir} eta={eta:.2f} — no data')
                sections.append(sec)

            all_cfd.append(sections)
            labels.append(label)
            colors.append(color)
            lws.append(lw)

        out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           '..', 'hpc_results', f'oneram6_cp_{model_name.lower()}.png')
        plot_cascade(exp, all_cfd, labels, colors, lws,
                     f'ONERA M6   $M$=0.8395, $\\alpha$=3.06°   {model_name} Model',
                     out)
