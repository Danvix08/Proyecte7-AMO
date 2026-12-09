from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linprog
import matplotlib.pyplot as plt

# Executar des de l'arrel del repositori: python 04_sensibilitat.py
DADES = Path('dades/processades')
FIGURES = Path('figures')
RESULTATS = Path('resultats')
E = (172 - 53.6) / (12 * 1000)  # kWh/CPU-hour incremental
preus = pd.read_csv(DADES / 'preus_electricitat.csv').sort_values('hora')
tasques = pd.read_csv(DADES / 'tasques.csv')
capacitat = pd.read_csv(DADES / 'capacitat.csv').sort_values('hora')
T = len(preus)
n = len(tasques)
assert preus.hora.tolist() == capacitat.hora.tolist() == list(range(T))
w = tasques.feina_cpu_h.to_numpy()
r = tasques.hora_inici.to_numpy(dtype=int)
d = tasques.hora_limit.to_numpy(dtype=int)
m = tasques.processadors.to_numpy()
p = preus.preu_eur_kwh.to_numpy()
C_base = capacitat.capacitat_cpu_h.to_numpy()
# Cada bloc de T variables correspon a una tasca.
c = np.tile(E * p, n)
A_eq = np.kron(np.eye(n), np.ones((1, T)))
A_ub = np.tile(np.eye(T), (1, n))

def resoldre(capacitat_h, terminis):
    C = np.broadcast_to(np.asarray(capacitat_h), (T,)).copy()
    bounds = [(0, m[j]) if r[j] <= t <= terminis[j] else (0, 0)
              for j in range(n) for t in range(T)]
    sol = linprog(c, A_ub=A_ub, b_ub=C, A_eq=A_eq, b_eq=w,
                  bounds=bounds, method='highs')
    if sol.status == 2:
        return {'factible': False, 'cost_incremental_eur': np.nan,
                'carrega_max_cpu_h': np.nan}
    if not sol.success:
        raise RuntimeError(sol.message)
    X = sol.x.reshape(n, T)
    tol = 1e-7
    assert np.allclose(X.sum(axis=1), w, atol=tol, rtol=0)
    assert np.all(X.sum(axis=0) <= C + tol)
    assert np.all(X >= -tol) and np.all(X <= m[:, None] + tol)
    admissible = (np.arange(T)[None, :] >= r[:, None]) & (np.arange(T)[None, :] <= terminis[:, None])
    assert np.all(np.abs(X[~admissible]) <= tol)
    return {'factible': True, 'cost_incremental_eur': float(sol.fun),
            'carrega_max_cpu_h': float(X.sum(axis=0).max())}

# Modifiquem un sol paràmetre cada vegada; el cost només és incremental.
base = resoldre(C_base, d)
assert base['factible']
files = []
for cores in [12, 24, 36, 48, 60]:
    files.append({'experiment': 'capacitat', 'valor': cores, **resoldre(cores, d)})
for hores in [4, 5, 6, 8, 10]:
    # No ampliem l'horitzó més enllà de les 24 hores.
    nous_terminis = np.minimum(r + hores - 1, T - 1)
    files.append({'experiment': 'finestra', 'valor': hores, **resoldre(C_base, nous_terminis)})
resum = pd.DataFrame(files)
resum['variacio_cost_vs_base_pct'] = 100 * (resum.cost_incremental_eur / base['cost_incremental_eur'] - 1)
print(resum.to_string(index=False, float_format=lambda x: f'{x:.6f}'))
RESULTATS.mkdir(exist_ok=True)
FIGURES.mkdir(exist_ok=True)
resum.to_csv(RESULTATS / 'sensibilitat.csv', index=False)
for experiment, xlabel in [('capacitat', 'Capacitat (CPU-hours per franja)'), ('finestra', 'Finestra nominal (hores)')]:
    sub = resum[resum.experiment == experiment]
    ok = sub[sub.factible]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(ok.valor, ok.cost_incremental_eur, 'o-', color='steelblue')
    ax.set_xticks(sub.valor)
    ax.axhline(base['cost_incremental_eur'], color='gray', ls='--', label='Escenari base')
    for x in sub.loc[~sub.factible, 'valor']:
        ax.annotate('No factible', (x, .08), xycoords=('data', 'axes fraction'), ha='center', color='firebrick')
    ax.set_xlabel(xlabel); ax.set_ylabel('Cost incremental òptim (€)')
    ax.grid(alpha=.25); ax.legend(); fig.tight_layout()
    fig.savefig(FIGURES / f'sensibilitat_{experiment}.png', dpi=200, bbox_inches='tight'); plt.close(fig)
