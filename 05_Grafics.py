from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Generació dels gràfics de la planificació òptima i de la comparació convencional vs. òptima
# Executar després de 02_optimitzacio.py i 03_comparacio.py: python 05_grafics.py
BASE = Path(__file__).resolve().parent
DADES = BASE / "dades" / "processades"
RESULTATS = BASE / "resultats"
FIGURES = BASE / "figures"


if __name__ == "__main__":
    preus = pd.read_csv(DADES / "preus_electricitat.csv").sort_values("hora")
    capacitat = pd.read_csv(DADES / "capacitat.csv").sort_values("hora")
    df_opt = pd.read_csv(RESULTATS / "planificacio_optima.csv")
    df_conv = pd.read_csv(RESULTATS / "planificacio_convencional.csv")

    p = preus["preu_eur_kwh"].to_numpy()
    C = capacitat["capacitat_cpu_h"].to_numpy()
    cols_hores = [f"hora_{t:02d}" for t in range(len(p))]

    carrega_opt = df_opt[cols_hores].to_numpy().sum(axis=0)
    carrega_conv = df_conv[cols_hores].to_numpy().sum(axis=0)
    hores = np.arange(len(p))

    FIGURES.mkdir(exist_ok=True)

    # Gràfic 1: Distribució horària de la planificació òptima
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(hores, carrega_opt, color="steelblue", label="Càrrega òptima")
    ax.axhline(C[0], color="gray", linestyle="--", label=f"Capacitat màxima ({C[0]:.0f} CPU-h)")
    ax.set_xlabel("Hora del dia")
    ax.set_ylabel("CPU-hours")
    ax.set_title("Distribució horària de la planificació òptima")
    ax.set_xticks(hores)
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIGURES / "carrega_optima.png", dpi=200)
    plt.close(fig)

    # Gràfic 2: Comparació Convencional (EDF) vs. Optimitzada (LP) amb preu OMIE
    fig, ax1 = plt.subplots(figsize=(9.5, 4.5))
    ax1.bar(hores - 0.2, carrega_conv, width=0.4, color="#d98b5f", label="Convencional (EDF)")
    ax1.bar(hores + 0.2, carrega_opt, width=0.4, color="steelblue", label="Optimitzada (LP)")
    ax1.axhline(C[0], color="gray", linestyle="--", label=f"Capacitat ({C[0]:.0f} CPU-h)")
    ax1.set_xlabel("Hora del dia")
    ax1.set_ylabel("CPU-hours")
    ax1.set_xticks(hores)
    ax1.grid(axis="y", alpha=0.25)

    ax2 = ax1.twinx()
    ax2.plot(hores, p, "o-", color="firebrick", linewidth=1.6, markersize=4, label="Preu OMIE (€/kWh)")
    ax2.set_ylabel("Preu (€/kWh)", color="firebrick")
    ax2.tick_params(axis="y", labelcolor="firebrick")

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left")
    ax1.set_title("Comparació de càrrega horària: Planificació convencional (EDF) vs. Optimitzada (LP)")
    fig.tight_layout()
    fig.savefig(FIGURES / "comparacio_planificacions.png", dpi=200)
    plt.close(fig)

    print("Gràfics generats a figures/: carrega_optima.png i comparacio_planificacions.png")
