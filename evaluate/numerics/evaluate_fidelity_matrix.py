import json
import os
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as patches
from matplotlib.ticker import MultipleLocator
from matplotlib.patches import ConnectionPatch
import cmcrameri.cm as cmc


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "../../plots")
os.makedirs(OUT_DIR, exist_ok=True)

style_path = os.path.join(BASE_DIR, "paper.mplstyle")
plt.style.use(style_path)

cmap = cmc.vik
norm = mcolors.TwoSlopeNorm(vmin=0.0, vcenter=0.999, vmax=1.0)



dx = 0.08      # horizontal shift of zoom panel (figure fraction); >0 = right
dy = 0.02      # vertical shift of zoom panel (figure fraction); >0 = up
hspace = 0.2   # vertical gap between the panels before the shift


def load(fn):
    with open(fn, 'r') as f:
        return json.load(f)

def plot_paper_matrix():
    DATA_DIR = os.path.join(BASE_DIR, "../../data")
    full = load(os.path.join(DATA_DIR,'fidelity_matrix_full.json'))
    zoom = load(os.path.join(DATA_DIR,'fidelity_matrix_zoom.json'))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7, 11),
                                gridspec_kw=dict(height_ratios=[1, 1], hspace=hspace))

    # ---------------- main plot ----------------
    data = full
    tau_max = max(data['tau_values'])
    N_max = max(data['N_values'])
    s = round(1/data['tau_values'][0])

    im = ax1.imshow(data['fidelity_matrix'], cmap=cmap, norm=norm,
                    origin='lower', aspect='auto', interpolation='none')
    cbar = fig.colorbar(im, ax=ax1, pad=0.03)

    xpoints = range(0, N_max)
    ypoints = [(x+1)*np.pi/2*s-1 for x in xpoints]
    ax1.scatter(xpoints, ypoints, marker="X", s=40, facecolors='black',
                edgecolors='white', linewidth=0.7)

    cbar.set_label(r"$F_{V_0}^{\min}$", fontsize=20, rotation=0, labelpad=-60)
    cbar.ax.yaxis.label.set_position((0, 1.125))
    cbar.set_ticks([0, 0.5, 0.999, 0.9995, 1])
    cbar.ax.set_yticklabels(['0', r'50\%', r'99.9\%', r'99.95\%', r'100\%'])
    cbar.ax.tick_params(labelsize=16)
    cbar.ax.minorticks_off()

    ax1.set_aspect(1/s)
    ax1.set_ylim(0, len(data['fidelity_matrix']))

    # x-ticks
    ax1.set_xticks(np.arange(0, N_max, 6))
    ax1.set_xticklabels([str(int(l)) for l in np.arange(1, N_max + 1, 6)], fontsize=16)
    ax1.xaxis.set_minor_locator(MultipleLocator(1))

    # y-ticks
    major_y = np.arange(np.pi*(s-1), tau_max*s-1, 2*np.pi*s)
    ax1.set_yticklabels([str(int(l)) for l in np.arange(1, tau_max/np.pi, 2)], fontsize=16)
    all_minor = [x for n, x in enumerate(np.arange((s-1)*np.pi/2, tau_max*s-1, s*np.pi/2))
                if n % 4 != 1]
    major_y = s*np.arange(1, tau_max/np.pi + 1e-9, 2)*np.pi - 1
    all_minor = s*np.arange(1, tau_max/(np.pi/2) + 1e-9)*np.pi/2 - 1
    ax1.set_yticks(major_y)
    ax1.yaxis.set_minor_locator(MultipleLocator(s))
    ax1.yaxis.set_minor_formatter(plt.NullFormatter())
    ax1.yaxis.set_ticks(np.setdiff1d(all_minor, major_y), minor=True)

    # labels
    ax1.set_xlabel(r"Trotter Steps $N$", fontsize=20, labelpad=10)
    ax1.xaxis.set_label_position('top')
    ax1.set_ylabel(r"Time Scale $\tau/\pi$", fontsize=20)
    ax1.tick_params(labelbottom=False, labeltop=True, pad=1)

    # zoom region (data coordinates of ax1)
    w = 2
    x0, x1 = -1, 19.5
    y0, y1 = 0, 20.5*s
    ax1.add_patch(patches.Rectangle((x0, y0), x1 - x0, y1 - y0,
                                    linewidth=w/3*2, edgecolor='black', facecolor='none'))

    # ---------------- zoom plot ----------------
    data = zoom
    tau_max = max(data['tau_values'])
    N_max = max(data['N_values'])
    s = 1/data['tau_values'][0]

    ax2.imshow(data['fidelity_matrix'], cmap=cmap, norm=norm,
            origin='lower', aspect='auto', interpolation='none')

    xpoints = range(N_max)
    ypoints = [(x+1)*np.pi/2*s for x in xpoints]
    ax2.scatter(xpoints, ypoints, marker="X", s=60, facecolors='black',
                edgecolors='white', linewidth=0.7)

    ax2.set_aspect(1/s)
    ax2.set_ylim(0, len(data['fidelity_matrix']))

    # x-ticks
    ax2.set_xticks(np.arange(0, N_max, 2))
    ax2.set_xticklabels([str(int(l)) for l in np.arange(1, N_max + 1, 2)], fontsize=16)
    ax2.xaxis.set_minor_locator(MultipleLocator(1))

    # y-ticks
    ax2.tick_params(labelright=True, labelleft=False, pad=1)
    major_y = np.arange((s-1)*np.pi, tau_max*s-1, s*np.pi)
    ax2.set_yticklabels([str(int(l)) for l in np.arange(1, tau_max/np.pi, 1)], fontsize=16)
    all_minor = np.arange((s-1)*np.pi/2, tau_max*s-1, s*np.pi)
    ax2.set_yticks(major_y)
    ax2.yaxis.set_minor_locator(MultipleLocator(s))
    ax2.yaxis.set_minor_formatter(plt.NullFormatter())
    ax2.yaxis.set_ticks(np.setdiff1d(all_minor, major_y), minor=True)

    # labels
    ax2.set_xlabel(r"Trotter Steps $N$", fontsize=20)
    ax2.yaxis.set_label_position('right')
    ax2.set_ylabel(r"Time Scale $\tau/\pi$", fontsize=20)

    for sp in ax2.spines.values():
        sp.set_linewidth(w/3*2)

    # ---------------- shift zoom panel ----------------
    fig.canvas.draw()                       # apply aspect so get_position is final
    pos = ax2.get_position()
    ax2.set_position([pos.x0 + dx, pos.y0 + dy, pos.width, pos.height])

    # ---------------- connectors ----------------
    xl = max(x0, ax1.get_xlim()[0])         # clamp to visible left edge of ax1
    yl = max(y0, ax1.get_ylim()[0])         # clamp to visible bottom edge of ax1

    # lower-left -> lower-left, upper-right -> upper-right
    for (xa, ya), (xb, yb) in [((xl, yl), (0, 0)),
                            ((x1, y1), (1, 1))]:
        fig.add_artist(ConnectionPatch(xyA=(xa, ya), coordsA=ax1.transData,
                                    xyB=(xb, yb), coordsB=ax2.transAxes,
                                    color='black', lw=w/3*2, zorder=10))

    fig.savefig(os.path.join(OUT_DIR,"paper-fidelity-matrix.pdf"), format='pdf', bbox_inches='tight')

def plot_fidelity_matrix(data):
    # import parameters
    tau_max = max(data['tau_values'])
    N_max = max(data['N_values'])
    s = round(1/data['tau_values'][0])

    fig, ax = plt.subplots()

    cmap = plt.get_cmap('Blues_r')
    cmap = cmc.vik#cmc.oslo.with_extremes(over="red")
    norm = mcolors.TwoSlopeNorm(
        vmin=0.0,
        vcenter=0.999,
        vmax=1.0
    )

    im = ax.imshow(data['fidelity_matrix'], cmap=cmap, norm=norm, origin='lower', aspect='auto', interpolation='none')
    cbar = fig.colorbar(im, ax=ax)

    xpoints = range(0,N_max)

    for n in range(1):
        ypoints = [(x+1)*(2*n+1)*np.pi/2*(s)-1 for x in xpoints]
        ax.scatter(xpoints, ypoints, marker="X", color='white', s=40, facecolors='black', edgecolors='white', linewidth=0.7)

    cbar.set_label(r"$F_{V_0}^{\min}$", fontsize=20, rotation=0, labelpad=-60)
    cbar.ax.yaxis.label.set_position((0, 1.125))
    cbar.set_ticks([0,0.5, 0.999,0.9995,1])
    cbar.ax.set_yticklabels([f'0',f'50%', f'99.9%',f'99.95%', f'100%'])
    cbar.ax.tick_params(labelsize=16)
    cbar.ax.minorticks_off()
    ax.set_aspect(1/s)

    ax.set_ylim(0, len(data['fidelity_matrix']))

    # x-ticks

    interval = 2

    major_ticks_x = np.arange(0, N_max, interval)
    major_labels_x = [str(int(label)) for label in np.arange(1, N_max + 1, interval)]
    ax.set_xticks(major_ticks_x)
    ax.set_xticklabels(major_labels_x, fontsize=16)
    ax.xaxis.set_minor_locator(MultipleLocator(1))


    # y-ticks
    ax.set_yticklabels([str(int(label)) for label in np.arange(1, tau_max/np.pi, 1)], fontsize=16)

    major_ticks_y = s*np.arange(1, tau_max/np.pi + 1e-9, 2)*np.pi - 1
    all_minor_ticks = s*np.arange(1, tau_max/(np.pi/2) + 1e-9)*np.pi/2 - 1

    ax.set_yticks(major_ticks_y)
    minor_ticks_y = np.setdiff1d(all_minor_ticks, major_ticks_y)
    ax.yaxis.set_minor_locator(MultipleLocator(s))
    ax.yaxis.set_minor_formatter(plt.NullFormatter())
    ax.yaxis.set_ticks(minor_ticks_y, minor=True)

    # labels

    ax.set_xlabel(r"Trotter Steps $N$", fontsize=20, labelpad=10)
    #ax.xaxis.set_label_position('top')
    ax.set_ylabel(r"Time Scale $\tau/\pi$", fontsize=20)


    #ax.tick_params(labelbottom=False, labeltop=True, pad=1)


    fig.savefig(os.path.join(OUT_DIR,"fidelity-matrix.pdf"), format='pdf', bbox_inches='tight', pad_inches=0.3)

plot_paper_matrix()

DATA_DIR = os.path.join(BASE_DIR, "../../data")
data = load(os.path.join(DATA_DIR,"fidelity_matrix_data.json"))
plot_fidelity_matrix(data)