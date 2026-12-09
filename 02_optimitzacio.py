from importlib import import_module
from pathlib import Path
import numpy as np
import pandas as pd

# Validació de l'escenari base i execució reutilitzant el model LP del component 3
comp3 = import_module("03_planificacio_optima")
BASE = Path(__file__).resolve().parent
DADES = BASE / "dades" / "processades"
RESULTATS = BASE / "resultats"


def optimitza(p, w, r, d, q, C, e=comp3.E):
    X, cost, _ = comp3.resoldre_lp(p, C, w, r, d, q, e=e)
    comp3.verificar_restriccions(X, w, C, r, d, q, nom="Escenari base")
    return X, cost


if __name__ == "__main__":
    preus = pd.read_csv(DADES / "preus_electricitat.csv").sort_values("hora")
    tasques = pd.read_csv(DADES / "tasques.csv")
    capacitat = pd.read_csv(DADES / "capacitat.csv").sort_values("hora")

    p = preus["preu_eur_kwh"].to_numpy()
    w = tasques["feina_cpu_h"].to_numpy()
    r = tasques["hora_inici"].to_numpy(dtype=int)
    d = tasques["hora_limit"].to_numpy(dtype=int)
    q = tasques["processadors"].to_numpy()
    C = capacitat["capacitat_cpu_h"].to_numpy()

    # Comprovem que és l'escenari acordat (30 tasques, hores 0-23, C_t=48, finestra de 6 h)
    if (
        len(w) != 30
        or len(p) != 24
        or len(C) != 24
        or not np.array_equal(preus["hora"], np.arange(24))
        or not np.array_equal(capacitat["hora"], np.arange(24))
        or not np.all(C == 48)
        or not np.all(d - r == 5)
        or not np.all((r >= 0) & (d < 24))
    ):
        raise ValueError("Revisa les dades de l'escenari base")

    x, cost = optimitza(p, w, r, d, q, C)
    print(f"Cost incremental òptim: {cost:.6f} €")
    print(f"Feina total: {x.sum():.2f} CPU-hours")
    print(f"Energia incremental: {comp3.E * x.sum():.4f} kWh")

    RESULTATS.mkdir(exist_ok=True)
    taula = pd.DataFrame(x, columns=[f"hora_{t:02d}" for t in range(24)])
    taula.insert(0, "id_tasca", tasques["id_tasca"])
    taula.to_csv(RESULTATS / "planificacio_optima.csv", index=False)
