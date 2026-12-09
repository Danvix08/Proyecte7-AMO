# Optimització de la planificació de tasques en centres de dades — Minimització del cost elèctric

**Projecte 7 · Grup 8** — *Ajust de Models d'Optimització*  
Grau en Enginyeria de Dades · Universitat Autònoma de Barcelona (Curs 2026–2027)  
**Autoria:** Màrius Sanz Barbero, Adrià Moreno Ureña, David Pal Polgar, David León Senso

---

## Descripció del projecte

Aquest repositori conté la implementació en Python d'un model de **Programació Lineal (LP)** per planificar l'execució horària de tasques computacionals en un centre de dades al llarg d'un dia (24 franges d'1 hora), amb l'objectiu de **minimitzar el cost elèctric** complint totes les restriccions operatives:

- **R1 — Compleció:** totes les tasques completen íntegrament la seva càrrega (`w_j` CPU-hours).
- **R2 — Capacitat:** la feina acumulada en cada hora no supera la capacitat disponible (`C_t = 48` CPU-hours).
- **R3 — Finestres temporals:** cada tasca només s'executa dins del seu interval admissible `[r_j, d_j]` (6 hores).
- **R4 — Paral·lelisme:** cap tasca supera en una hora el nombre de processadors assignats (`m_j = P_j` CPU-hours).
- **R5 — No-negativitat:** totes les variables de decisió `x_{jt}` són majors o iguals a zero.

### Fonts de dades i paràmetres de l'escenari base

- **Preus elèctrics (OMIE):** preus horaris del mercat diari espanyol (26/11/2026), convertits a `€/kWh`.
- **Tasques computacionals (Gaia Cluster):** mostra reproduïble (`seed = 42`) de 30 tasques *batch* del Parallel Workloads Archive (27/05/2014), amb una càrrega total de `170,83 CPU-hours`.
- **Capacitat i energia (SPECpower):** partició simulada de 4 nodes de 12 nuclis (`48 CPU-hours/franja`) basada en el servidor HP ProLiant DL380 G7 (`53,6 W` en repòs i `172 W` a plena càrrega), amb coeficient energètic incremental `e = (172 - 53,6) / (12 · 1000) ≈ 0,009867 kWh/CPU-hour`.

---

## Estructura del repositori

```text
Proyecte7-AMO/
├── dades/
│   └── processades/
│       ├── preus_electricitat.csv    # 24 preus horaris d'OMIE (€/kWh)
│       ├── tasques.csv               # 30 tasques amb càrrega, finestra i processadors
│       └── capacitat.csv             # Capacitat disponible per franja (48 CPU-h)
├── figures/                          # Gràfics del preprocessament, càrrega òptima i sensibilitat
├── resultats/
│   ├── planificacio_optima.csv       # Matriu òptima 30 x 24 (CPU-hours per tasca i hora)
│   └── sensibilitat.csv              # Resultats dels experiments de capacitat i finestra
├── 01_preprocessament.ipynb          # Filtratge, neteja i validació de les dades d'OMIE i Gaia
├── 02_optimitzacio.py                # Funció d'optimització base i generació de sortides
├── 03_planificacio_optima.py         # Model LP amb SciPy linprog (HiGHS) i verificació R1-R5
├── 04_sensibilitat.py                # Anàlisi de sensibilitat (capacitat i longitud de finestra)
├── README_dades.md                   # Notes sobre la descàrrega de les dades originals
└── README.md
```

---

## Requisits i instal·lació

Cal disposar de **Python 3.10+** i instal·lar les llibreries següents des de l'arrel del repositori:

```bash
pip install numpy pandas scipy matplotlib jupyter tzdata
```

---

## Com reproduir els resultats

Els fitxers CSV de `dades/processades/` ja estan generats i llestos per executar els models directament.

### 1. Preprocessament de dades (opcional)
Per regenerar els CSV i els gràfics exploratoris des dels fitxers originals d'OMIE i Gaia (vegeu les rutes d'origen a `README_dades.md`):

```bash
jupyter notebook 01_preprocessament.ipynb
```

### 2. Resolució del model LP i verificació de restriccions
Executa el solver **HiGHS Dual Simplex (`highs-ds`)** de `scipy.optimize.linprog`, verifica el compliment de les restriccions **R1–R5** i desa la planificació òptima a `resultats/planificacio_optima.csv` i el gràfic a `figures/carrega_optima.png`:

```bash
python 03_planificacio_optima.py
```

### 3. Anàlisi de sensibilitat
Avalua com canvia la factibilitat i el cost incremental òptim en variar la capacitat del clúster (`12, 24, 36, 48, 60` CPU-h/franja) i la durada de les finestres temporals (`4, 5, 6, 8, 10` hores), generant `resultats/sensibilitat.csv` i els gràfics a `figures/`:

```bash
python 04_sensibilitat.py
```

---

## Resum de resultats (escenari base)

| Mètrica | Valor |
|---|---|
| Tasques planificades (`n`) | 30 tasques (100 % dins la seva finestra) |
| Feina total completada | 170,83 CPU-hours |
| Energia incremental de les tasques | 1,6855 kWh |
| Energia total dels servidors (amb repòs) | 6,8311 kWh |
| **Cost incremental òptim** | **0,242564 €** |
| **Cost total dels servidors (amb repòs)** | **1,242628 €** |
| Càrrega horària màxima | 48,00 / 48 CPU-hours (franja 15 h) |
| Verificació de restriccions (R1–R5) | Totes complertes (`OK`) |
