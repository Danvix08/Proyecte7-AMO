from pathlib import Path
import time
import numpy as np
import pandas as pd
from scipy.optimize import linprog
import matplotlib.pyplot as plt

# Rutes i constant energètica incremental: (172 - 53,6) / (12 * 1000) kWh/CPU-hour
BASE = Path(__file__).resolve().parent
DADES = BASE / "dades" / "processades"
RESULTATS = BASE / "resultats"
FIGURES = BASE / "figures"
E = (172.0 - 53.6) / (12.0 * 1000.0)


def resoldre_lp(p, C, w, r, d, m, e=E):
    n = len(w)
    T = len(p)
    n_vars = n * T

    # Funció objectiu: minimitzar sum_{j,t} (e * p_t) * x_{jt}
    c = np.zeros(n_vars)
    for j in range(n):
        for t in range(T):
            c[j * T + t] = e * p[t]

    # R1 (Compleció): cada tasca ha de completar tota la seva feina w_j
    A_eq = np.zeros((n, n_vars))
    for j in range(n):
        A_eq[j, j * T : (j + 1) * T] = 1.0
    b_eq = w

    # R2 (Capacitat): la càrrega de cada hora no pot superar C_t
    A_ub = np.zeros((T, n_vars))
    for t in range(T):
        for j in range(n):
            A_ub[t, j * T + t] = 1.0
    b_ub = C

    # R3 (Finestres), R4 (Paral·lelisme) i R5 (No-negativitat)
    bounds = []
    for j in range(n):
        for t in range(T):
            if r[j] <= t <= d[j]:
                bounds.append((0.0, m[j]))
            else:
                bounds.append((0.0, 0.0))

    t0 = time.perf_counter()
    res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs-ds")
    temps_s = time.perf_counter() - t0

    if not res.success:
        raise RuntimeError(f"No s'ha trobat solució òptima: {res.message}")

    X = res.x.reshape(n, T)
    return X, float(res.fun), temps_s


def verificar_restriccions(X, w, C, r, d, m, nom="Planificació òptima", tol=1e-7):
    n, T = X.shape

    # R1: sum_t x_{jt} = w_j
    ok_r1 = np.allclose(X.sum(axis=1), w, atol=tol, rtol=0)

    # R2: sum_j x_{jt} <= C_t
    ok_r2 = np.all(X.sum(axis=0) <= C + tol)

    # R3: x_{jt} = 0 fora de [r_j, d_j]
    ok_r3 = True
    for j in range(n):
        for t in range(T):
            if not (r[j] <= t <= d[j]) and abs(X[j, t]) > tol:
                ok_r3 = False

    # R4: x_{jt} <= m_j
    ok_r4 = np.all(X <= m[:, None] + tol)

    # R5: x_{jt} >= 0
    ok_r5 = np.all(X >= -tol)

    comprovacions = {
        "R1 Compleció (sum_t x_jt = w_j)": ok_r1,
        "R2 Capacitat (sum_j x_jt <= C_t)": ok_r2,
        "R3 Finestres (x_jt = 0 fora [r_j, d_j])": ok_r3,
        "R4 Paral·lelisme (x_jt <= m_j)": ok_r4,
        "R5 No-negativitat (x_jt >= 0)": ok_r5,
    }

    print(f"\nVerificació de les restriccions ({nom}):")
    for nom, ok in comprovacions.items():
        print(f"  {nom}: {'OK' if ok else 'ERROR'}")

    assert all(comprovacions.values()), "S'ha incomplert alguna restricció del model!"


if __name__ == "__main__":
    # 1. Carreguem les dades preprocessades
    preus = pd.read_csv(DADES / "preus_electricitat.csv").sort_values("hora")
    tasques = pd.read_csv(DADES / "tasques.csv")
    capacitat = pd.read_csv(DADES / "capacitat.csv").sort_values("hora")

    p = preus["preu_eur_kwh"].to_numpy()
    C = capacitat["capacitat_cpu_h"].to_numpy()
    w = tasques["feina_cpu_h"].to_numpy()
    r = tasques["hora_inici"].to_numpy(dtype=int)
    d = tasques["hora_limit"].to_numpy(dtype=int)
    m = tasques["processadors"].to_numpy()

    # 2. Resolem el model matemàtic amb SciPy linprog
    X_opt, cost_opt, temps = resoldre_lp(p, C, w, r, d, m)

    # 3. Verifiquem totes les restriccions (R1 - R5)
    verificar_restriccions(X_opt, w, C, r, d, m)

    # 4. Mostrem els resultats principals
    cost_base = float(np.sum((4 * 53.6 / 1000.0) * p))
    print(f"\nResultats de la planificació òptima:")
    print(f"  Feina total completada:   {X_opt.sum():.2f} CPU-hours")
    print(f"  Energia incremental:      {X_opt.sum() * E:.4f} kWh")
    print(f"  Cost incremental òptim:   {cost_opt:.6f} €")
    print(f"  Cost total (amb repòs):   {cost_opt + cost_base:.6f} €")
    print(f"  Càrrega màxima horària:   {X_opt.sum(axis=0).max():.2f} / {C.max():.0f} CPU-hours")
    print(f"  Temps de resolució:       {temps * 1000:.2f} ms")

    # 5. Guardem la planificació òptima i el gràfic de càrrega horària
    RESULTATS.mkdir(exist_ok=True)
    FIGURES.mkdir(exist_ok=True)

    columnes_hores = [f"hora_{t:02d}" for t in range(len(p))]
    taula_opt = pd.DataFrame(X_opt, columns=columnes_hores)
    taula_opt.insert(0, "id_tasca", tasques["id_tasca"])
    taula_opt.to_csv(RESULTATS / "planificacio_optima.csv", index=False)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(range(24), X_opt.sum(axis=0), color="steelblue", label="Càrrega òptima")
    ax.axhline(C[0], color="gray", linestyle="--", label="Capacitat màxima (48 CPU-h)")
    ax.set_xlabel("Hora del dia")
    ax.set_ylabel("CPU-hours")
    ax.set_title("Distribució horària de la planificació òptima")
    ax.set_xticks(range(24))
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIGURES / "carrega_optima.png", dpi=200)
    plt.close(fig)
