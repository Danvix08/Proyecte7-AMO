import numpy as np
import pandas as pd
from scipy.optimize import linprog
import matplotlib.pyplot as plt


def optimitza(p, w, r, d, q, C, e=0.00986667):
    n, T = len(w), len(p)
    c = np.zeros(n * T)
    A_eq = np.zeros((n, n * T))
    A_ub = np.zeros((T, n * T))
    bounds = []

    # Cada variable representa la feina de la tasca j a l'hora t.
    for j in range(n):
        for t in range(T):
            k = j * T + t
            c[k] = e * p[t]
            A_eq[j, k] = 1  # Completar cada tasca
            A_ub[t, k] = 1  # Capacitat de cada hora
            if r[j] <= t <= d[j]:
                bounds.append((0, q[j]))
            else:
                bounds.append((0, 0))

    resultat = linprog(c, A_eq=A_eq, b_eq=w, A_ub=A_ub,
                       b_ub=C, bounds=bounds, method='highs-ds')
    if not resultat.success:
        raise ValueError(resultat.message)

    x = resultat.x.reshape(n, T)
    carrega = x.sum(axis=0)
    tol = 1e-7
    # Verificació independent de les cinc restriccions.
    finestres = True
    for j in range(n):
        for t in range(T):
            if not (r[j] <= t <= d[j]) and abs(x[j, t]) > tol:
                finestres = False
    comprovacions = {
        'R1 Compleció': np.all(abs(x.sum(axis=1) - w) <= tol),
        'R2 Capacitat': np.all(carrega <= C + tol),
        'R3 Finestres': finestres,
        'R4 Paral·lelisme': np.all(x <= q[:, None] + tol),
        'R5 No-negativitat': np.all(x >= -tol)
    }
    for nom, correcte in comprovacions.items():
        print(nom, ':', 'OK' if correcte else 'ERROR')
    if not all(comprovacions.values()):
        raise ValueError('La planificació no és vàlida')
    return x, resultat.fun


if __name__ == '__main__':
    # Adapta els noms de les columnes als CSV del component 2 si cal.
    preus = pd.read_csv('dades/processades/preus_electricitat.csv').sort_values('hora')
    tasques = pd.read_csv('dades/processades/tasques.csv')
    capacitat = pd.read_csv('dades/processades/capacitat.csv').sort_values('hora')
    p = preus['preu_eur_kwh'].to_numpy()
    w = tasques['feina_cpu_h'].to_numpy()
    r = tasques['hora_inici'].to_numpy()
    d = tasques['hora_limit'].to_numpy()
    q = tasques['processadors'].to_numpy()
    C = capacitat['capacitat_cpu_h'].to_numpy()

    # Comprovem que és l'escenari acordat (hores 0-23, termini inclusiu).
    if (len(w) != 30 or len(p) != 24 or len(C) != 24
            or not np.array_equal(preus['hora'], np.arange(24))
            or not np.array_equal(capacitat['hora'], np.arange(24))
            or not np.all(C == 48) or not np.all(d-r == 5)
            or not np.all((r >= 0) & (d < 24) & (r == np.floor(r)))):
        raise ValueError('Revisa les dades de l’escenari base')

    x, cost = optimitza(p, w, r, d, q, C)
    print(f'Cost incremental òptim: {cost:.6f} €')
    print(f'Feina total: {x.sum():.2f} CPU-hours')
    print(f'Energia incremental: {0.00986667*x.sum():.4f} kWh')
    if abs(cost - 0.242564) > 0.00005:
        print('Avís: el cost difereix del valor de referència de l’informe')

    taula = pd.DataFrame(x, columns=[f'hora_{t:02d}' for t in range(24)])
    taula.insert(0, 'id_tasca', tasques['id_tasca'])
    taula.to_csv('planificacio_optima.csv', index=False)
    plt.bar(range(24), x.sum(axis=0), label='Càrrega òptima')
    plt.axhline(48, linestyle='--', color='gray', label='Capacitat')
    plt.xlabel('Hora del dia')
    plt.ylabel('CPU-hours')
    plt.xticks(range(24))
    plt.legend()
    plt.tight_layout()
    plt.savefig('carrega_optima.png', dpi=150)
    plt.close()
