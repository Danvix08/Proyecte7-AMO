import time
import numpy as np
import pandas as pd
from scipy.optimize import linprog

# ==========================================
# 1. CARGA DE DATOS Y PARÁMETROS
# ==========================================
df_preus = pd.read_csv("preus_electricitat.csv")   # Esperado: hora (0..23), preu_eur_kwh
df_tasques = pd.read_csv("tasques.csv")            # Esperado: job_id, w_j, r_j, d_j, m_j (o P_j)
df_cap = pd.read_csv("capacitat.csv")              # Esperado: hora (0..23), C_t

# Ajusta estos nombres si tus columnas se llaman distinto
p = df_preus["preu_eur_kwh"].to_numpy(dtype=float)          # (24,) €/kWh
C = df_cap["C_t"].to_numpy(dtype=float)                     # (24,) CPU-hours
w = df_tasques["w_j"].to_numpy(dtype=float)                 # (n,)  CPU-hours
r = df_tasques["r_j"].to_numpy(dtype=int)                   # (n,)  hora inicial
d = df_tasques["d_j"].to_numpy(dtype=int)                   # (n,)  hora final
m = df_tasques["m_j"].to_numpy(dtype=float)                 # (n,)  límite paralelismo (P_j)

n = len(w)
T = len(p)  # 24 franjas
e = (172.0 - 53.6) / (12.0 * 1000.0)                        # 0.00986667 kWh/CPU-hour
P_base_kw = 4 * 0.0536                                      # 4 nodos en reposo (kW)
cost_base = float(np.sum(P_base_kw * p))                    # Coste base fijo B (€)
energia_base = P_base_kw * T                                # 5.1456 kWh


# ==========================================
# 2. MODELO DE PROGRAMACIÓN LINEAL (HiGHS)
# ==========================================
def resoldre_lp(p, C, w, r, d, m, e, method="highs-ds"):
    n_jobs, n_hours = len(w), len(p)
    n_vars = n_jobs * n_hours

    # Vector de costes c: índice k = j * 24 + t
    c = np.tile(p * e, n_jobs)

    # R1: Compleción exacta de cada tasca (sum_t x_jt = w_j)
    A_eq = np.zeros((n_jobs, n_vars))
    for j in range(n_jobs):
        A_eq[j, j * n_hours : (j + 1) * n_hours] = 1.0
    b_eq = w.copy()

    # R2: Capacidad horaria (sum_j x_jt <= C_t)
    A_ub = np.zeros((n_hours, n_vars))
    for t in range(n_hours):
        A_ub[t, t::n_hours] = 1.0
    b_ub = C.copy()

    # R3, R4 y R5: Ventanas temporales, paralelismo y no-negatividad
    bounds = []
    for j in range(n_jobs):
        for t in range(n_hours):
            if r[j] <= t <= d[j]:
                bounds.append((0.0, m[j]))
            else:
                bounds.append((0.0, 0.0))

    t0 = time.perf_counter()
    res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method=method)
    temps_s = time.perf_counter() - t0

    if not res.success:
        raise ValueError(f"El modelo no ha encontrado solución óptima ({method}): {res.message}")

    X = res.x.reshape((n_jobs, n_hours))

    # Variables duales (precios sombra KKT):
    # En SciPy, ineqlin.marginals = dZ*/db_ub <= 0 -> lambda_t = -marginals >= 0
    lambda_t = -res.ineqlin.marginals
    cost_marginal_j = res.eqlin.marginals  # Equivale a -mu_j

    return {
        "X": X,
        "cost_inc": float(res.fun),
        "temps_s": temps_s,
        "lambda_t": lambda_t,
        "cost_marginal_j": cost_marginal_j,
        "res": res,
    }


# ==========================================
# 3. PLANIFICACIÓN CONVENCIONAL (LÍNEA BASE)
# ==========================================
def planificacio_convencional(C, w, r, d, m):
    """
    Ejecuta cada tarea tan pronto como llega (desde r_j), respetando m_j y C_t.
    En caso de empate en una hora, prioriza la tarea con deadline (d_j) más cercano (EDF).
    """
    n_jobs, n_hours = len(w), len(C)
    X = np.zeros((n_jobs, n_hours))
    restant = w.copy()

    for t in range(n_hours):
        cap_disp = C[t]
        # Tareas disponibles en la franja t con trabajo pendiente
        candidates = [j for j in range(n_jobs) if r[j] <= t <= d[j] and restant[j] > 1e-9]
        # Ordenar por deadline más próximo (EDF) y luego por llegada
        candidates.sort(key=lambda j: (d[j], r[j], j))

        for j in candidates:
            if cap_disp <= 1e-9:
                break
            assignat = min(restant[j], m[j], cap_disp)
            X[j, t] = assignat
            restant[j] -= assignat
            cap_disp -= assignat

    return X


# ==========================================
# 4. VERIFICACIÓN Y MÉTRICAS
# ==========================================
def verificar_restriccions(X, w, C, r, d, m, tol=1e-6):
    err_r1 = np.max(np.abs(X.sum(axis=1) - w))
    err_r2 = np.max(X.sum(axis=0) - C)
    fora_finestra = sum(
        X[j, t] for j in range(len(w)) for t in range(len(C)) if not (r[j] <= t <= d[j])
    )
    err_r4 = np.max(X - m[:, None])
    err_r5 = np.min(X)

    assert err_r1 <= tol, f"Incumple R1 (compleción): max err = {err_r1}"
    assert err_r2 <= tol, f"Incumple R2 (capacidad): exceso = {err_r2}"
    assert fora_finestra <= tol, f"Incumple R3 (ventanas): {fora_finestra}"
    assert err_r4 <= tol, f"Incumple R4 (paralelismo): exceso = {err_r4}"
    assert err_r5 >= -tol, f"Incumple R5 (no-negatividad): min = {err_r5}"


def calcular_metriques(X, p, C, e, cost_base, energia_base, temps_s=None):
    cost_inc = float(np.sum(X * (p * e)[None, :]))
    cost_tot = cost_inc + cost_base
    energia_inc = float(np.sum(X) * e)
    us_cap_pct = (X.sum(axis=0) / C) * 100.0
    return {
        "Cost incremental (€)": cost_inc,
        "Cost total servidors (€)": cost_tot,
        "Energia incremental (kWh)": energia_inc,
        "Energia total (kWh)": energia_inc + energia_base,
        "Ús mitjà capacitat (%)": float(np.mean(us_cap_pct)),
        "Ús màxim capacitat (%)": float(np.max(us_cap_pct)),
        "Temps resolució (s)": temps_s,
    }


# ==========================================
# 5. EJECUCIÓN Y COMPARATIVA
# ==========================================
sol_ds = resoldre_lp(p, C, w, r, d, m, e, method="highs-ds")
sol_ipm = resoldre_lp(p, C, w, r, d, m, e, method="highs-ipm")
X_conv = planificacio_convencional(C, w, r, d, m)

verificar_restriccions(sol_ds["X"], w, C, r, d, m)
verificar_restriccions(sol_ipm["X"], w, C, r, d, m)
verificar_restriccions(X_conv, w, C, r, d, m)

met_conv = calcular_metriques(X_conv, p, C, e, cost_base, energia_base)
met_opt = calcular_metriques(sol_ds["X"], p, C, e, cost_base, energia_base, sol_ds["temps_s"])

estalvi_abs = met_conv["Cost incremental (€)"] - met_opt["Cost incremental (€)"]
estalvi_inc_pct = (estalvi_abs / met_conv["Cost incremental (€)"]) * 100
estalvi_tot_pct = (estalvi_abs / met_conv["Cost total servidors (€)"]) * 100

print(f"Diferencia highs-ds vs highs-ipm: {abs(sol_ds['cost_inc'] - sol_ipm['cost_inc']):.2e} €")
print(f"Estalvi absolut: {estalvi_abs:.4f} €")
print(f"Estalvi sobre cost incremental: {estalvi_inc_pct:.2f} %")
print(f"Estalvi sobre cost total servidors: {estalvi_tot_pct:.2f} %")
print("\nTaula comparativa:")
print(pd.DataFrame({"Convencional": met_conv, "Optimitzada (HiGHS-DS)": met_opt}))
