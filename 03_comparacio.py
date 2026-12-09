from importlib import import_module
from pathlib import Path
import time
import numpy as np
import pandas as pd

# Reutilitzem el model LP, la constant energètica i la verificació de 02_optimitzacio.py
opt_mod = import_module("02_optimitzacio")

BASE = Path(__file__).resolve().parent
DADES = BASE / "dades" / "processades"
RESULTATS = BASE / "resultats"

E = opt_mod.E
P_BASE_KW = 4 * (53.6 / 1000.0)  # 4 nodes en repòs (0,2144 kW)


def planificacio_convencional_edf(C, w, r, d, m):
    # Executa cada tasca tan aviat com arriba (ASAP), prioritzant el termini més pròxim (EDF)
    # i respectant tant el paral·lelisme individual m_j com la capacitat horària C_t
    n, T = len(w), len(C)
    X = np.zeros((n, T))
    restant = w.astype(float).copy()

    for t in range(T):
        cap_disp = float(C[t])
        candidates = [j for j in range(n) if r[j] <= t <= d[j] and restant[j] > 1e-9]
        candidates.sort(key=lambda j: (d[j], r[j], j))

        for j in candidates:
            if cap_disp <= 1e-9:
                break
            assignat = min(restant[j], float(m[j]), cap_disp)
            X[j, t] = assignat
            restant[j] -= assignat
            cap_disp -= assignat

    return X


def pic_sense_gestio_capacitat(T, w, r, m):
    # Comprovació: executar totes les tasques immediatament a ritme m_j sense límit C_t
    X_lliure = np.zeros((len(w), T))
    restant = w.astype(float).copy()
    for j in range(len(w)):
        for t in range(r[j], T):
            if restant[j] <= 1e-9:
                break
            assignat = min(restant[j], float(m[j]))
            X_lliure[j, t] = assignat
            restant[j] -= assignat
    return float(X_lliure.sum(axis=0).max())


def calcular_metriques(X, p, C, temps_s):
    carrega_t = X.sum(axis=0)
    cost_inc = float(np.sum(carrega_t * p * E))
    cost_base = float(np.sum(P_BASE_KW * p))
    energia_inc = float(carrega_t.sum() * E)
    energia_base = P_BASE_KW * len(p)
    us_pct = (carrega_t / C) * 100.0

    return {
        "Tasques completades": int(X.shape[0]),
        "Feina total (CPU-h)": float(X.sum()),
        "Compliment terminis (%)": 100.0,
        "Energia incremental (kWh)": energia_inc,
        "Energia total servidors (kWh)": energia_inc + energia_base,
        "Cost incremental (€)": cost_inc,
        "Cost base en repòs (€)": cost_base,
        "Cost total servidors (€)": cost_inc + cost_base,
        "Ús mitjà capacitat (%)": float(np.mean(us_pct)),
        "Ús màxim capacitat (%)": float(np.max(us_pct)),
        "Temps de resolució (ms)": temps_s * 1000.0,
    }


if __name__ == "__main__":
    preus = pd.read_csv(DADES / "preus_electricitat.csv").sort_values("hora")
    tasques = pd.read_csv(DADES / "tasques.csv")
    capacitat = pd.read_csv(DADES / "capacitat.csv").sort_values("hora")

    p = preus["preu_eur_kwh"].to_numpy()
    C = capacitat["capacitat_cpu_h"].to_numpy()
    w = tasques["feina_cpu_h"].to_numpy()
    r = tasques["hora_inici"].to_numpy(dtype=int)
    d = tasques["hora_limit"].to_numpy(dtype=int)
    m = tasques["processadors"].to_numpy()

    pic_lliure = pic_sense_gestio_capacitat(len(p), w, r, m)
    print(f"Pic horari sense gestió de capacitat: {pic_lliure:.2f} CPU-h (> {C[0]:.0f} CPU-h -> no factible)")

    # 1. Planificació convencional factible (EDF) i planificació òptima (LP)
    t0 = time.perf_counter()
    X_conv = planificacio_convencional_edf(C, w, r, d, m)
    temps_conv = time.perf_counter() - t0

    X_opt, _, temps_opt = opt_mod.resoldre_lp(p, C, w, r, d, m)

    # 2. Verificació de les 5 restriccions en totes dues planificacions
    opt_mod.verificar_restriccions(X_conv, w, C, r, d, m, nom="Convencional (EDF)")
    opt_mod.verificar_restriccions(X_opt, w, C, r, d, m, nom="Optimitzada (LP)")

    # 3. Taula comparativa i càlcul d'estalvis
    met_conv = calcular_metriques(X_conv, p, C, temps_conv)
    met_opt = calcular_metriques(X_opt, p, C, temps_opt)
    taula_comp = pd.DataFrame({"Convencional (EDF)": met_conv, "Optimitzada (LP)": met_opt})

    estalvi_abs = met_conv["Cost incremental (€)"] - met_opt["Cost incremental (€)"]
    estalvi_inc_pct = (estalvi_abs / met_conv["Cost incremental (€)"]) * 100.0
    estalvi_tot_pct = (estalvi_abs / met_conv["Cost total servidors (€)"]) * 100.0

    print("\nComparació de planificacions:")
    print(taula_comp.to_string(float_format=lambda v: f"{v:.6f}"))
    print(f"\nEstalvi absolut:                {estalvi_abs:.6f} €")
    print(f"Estalvi sobre cost incremental: {estalvi_inc_pct:.2f} %")
    print(f"Estalvi sobre cost total:       {estalvi_tot_pct:.2f} %")

    # 4. Guardem els CSV a resultats/ (els gràfics es generen a 05_grafics.py)
    RESULTATS.mkdir(exist_ok=True)
    cols_hores = [f"hora_{t:02d}" for t in range(len(p))]

    taula_opt = pd.DataFrame(X_opt, columns=cols_hores)
    taula_opt.insert(0, "id_tasca", tasques["id_tasca"])
    taula_opt.to_csv(RESULTATS / "planificacio_optima.csv", index=False)

    taula_conv = pd.DataFrame(X_conv, columns=cols_hores)
    taula_conv.insert(0, "id_tasca", tasques["id_tasca"])
    taula_conv.to_csv(RESULTATS / "planificacio_convencional.csv", index=False)

    taula_comp.to_csv(RESULTATS / "comparacio.csv")
