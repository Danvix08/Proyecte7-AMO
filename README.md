# Optimització de la planificació de tasques en centres de dades — Minimització del cost elèctric

**Projecte 7 · Grup 8** — *Ajust de Models d'Optimització*  
Grau en Enginyeria de Dades · Universitat Autònoma de Barcelona (Curs 2026–2027)  
**Autoria:** Màrius Sanz Barbero, Adrià Moreno Ureña, David Pal Polgar, David León Senso

---

## Descripció del projecte

Aquest repositori conté la implementació en Python d'un model de **Programació Lineal (LP)** per planificar l'execució horària de tasques computacionals en un centre de dades al llarg d'un dia (24 franges d'1 hora), amb l'objectiu de **minimitzar el cost elèctric** complint les cinc restriccions operatives del model:

- **R1 — Compleció:** totes les tasques completen íntegrament la seva càrrega (`w_j` CPU-hours).
- **R2 — Capacitat:** la feina acumulada en cada hora no supera la capacitat disponible (`C_t = 48` CPU-hours).
- **R3 — Finestres temporals:** cada tasca només s'executa dins del seu interval admissible `[r_j, d_j]` (6 hores).
- **R4 — Paral·lelisme:** cap tasca supera en una hora el nombre de processadors assignats (`m_j = P_j` CPU-hours).
- **R5 — No-negativitat:** totes les variables de decisió `x_{jt}` són majors o iguals a zero.

### Fonts de dades i paràmetres de l'escenari base

- **Preus elèctrics (OMIE):** preus horaris del mercat diari espanyol (26/11/2026), convertits a `€/kWh` (mínim `0,1100 €/kWh` a les 12 h, màxim `0,2755 €/kWh` a les 20 h, mitjana `0,1944 €/kWh`).
- **Tasques computacionals (Gaia Cluster):** mostra reproduïble (`seed = 42`) de 30 tasques *batch* del Parallel Workloads Archive (27/05/2014), amb una càrrega total de `170,83 CPU-hours`.
- **Capacitat i energia (SPECpower):** partició simulada de 4 nodes de 12 nuclis (`48 CPU-hours/franja`) basada en el servidor HP ProLiant DL380 G7 (`53,6 W` en repòs i `172 W` a plena càrrega), amb coeficient energètic incremental `e = (172 - 53,6) / (12 · 1000) ≈ 0,009867 kWh/CPU-hour` i potència base en repòs de `0,2144 kW` (`5,1456 kWh/dia`, cost fix `1,000064 €`).

---

## Estructura del repositori

```text
Proyecte7-AMO/
├── dades/
│   └── processades/
│       ├── preus_electricitat.csv        # 24 preus horaris d'OMIE (€/kWh)
│       ├── tasques.csv                   # 30 tasques amb càrrega, finestra i processadors
│       └── capacitat.csv                 # Capacitat disponible per franja (48 CPU-h)
├── figures/
│   ├── preus_electricitat.png            # Perfil horari de preus OMIE
│   ├── filtratge_gaia.png                # Resum del filtratge de tasques de Gaia
│   ├── carrega_tasques.png               # Distribució de càrrega de les 30 tasques
│   ├── demanda_capacitat.png             # Arribada horària de càrrega vs. capacitat
│   ├── carrega_optima.png                # Distribució horària de la planificació òptima
│   ├── comparacio_planificacions.png     # Comparació horària Convencional (EDF) vs. Optimitzada
│   ├── sensibilitat_capacitat.png        # Cost òptim segons la capacitat disponible
│   └── sensibilitat_finestra.png         # Cost òptim segons l'amplitud de la finestra
├── resultats/
│   ├── planificacio_optima.csv           # Matriu òptima 30 x 24 (CPU-hours per tasca i hora)
│   ├── planificacio_convencional.csv     # Matriu convencional EDF 30 x 24
│   ├── comparacio.csv                    # Taula comparativa de mètriques i estalvis
│   └── sensibilitat.csv                  # Resultats dels experiments de sensibilitat
├── 01_preprocessament.ipynb              # Filtratge, neteja i validació de dades OMIE i Gaia
├── 02_optimitzacio.py                    # Model LP amb SciPy linprog (HiGHS-DS) i verificació R1-R5
├── 03_comparacio.py                      # Comparació amb la planificació convencional (EDF)
├── 04_sensibilitat.py                    # Anàlisi de sensibilitat (capacitat i finestra temporal)
├── 05_grafics.py                         # Generació dels gràfics de planificació òptima i comparativa
├── requirements.txt                      # Dependències de Python del projecte
├── README_dades.md                       # Notes sobre la descàrrega de les dades originals
└── README.md
```

---

## Requisits i instal·lació

Cal disposar de **Python 3.10+** i instal·lar les dependències des de l'arrel del repositori:

```bash
pip install -r requirements.txt
```

---

## Com reproduir els resultats

Els fitxers CSV de `dades/processades/` ja estan preparats per executar els scripts directament des de l'arrel del repositori:

```bash
# 1. (Opcional) Regenerar els CSV i gràfics exploratoris des dels originals
jupyter notebook 01_preprocessament.ipynb

# 2. Resoldre el model LP amb SciPy linprog (HiGHS) i verificar les 5 restriccions (R1-R5)
python 02_optimitzacio.py

# 3. Comparar la planificació convencional (EDF) amb l'optimitzada (LP)
python 03_comparacio.py

# 4. Executar l'anàlisi de sensibilitat (capacitat i finestres temporals)
python 04_sensibilitat.py

# 5. Generar els gràfics de càrrega òptima i comparativa a figures/
python 05_grafics.py
```

---

## Resultats finals (escenari base)

### Comparació: Planificació Convencional (EDF) vs. Planificació Optimitzada (LP)

| Mètrica | Convencional (EDF) | Optimitzada (LP) | Diferència / Estalvi |
|---|---|---|---|
| Tasques completades | 30 / 30 | 30 / 30 | 100 % dins termini |
| Feina total completada | 170,83 CPU-hours | 170,83 CPU-hours | Mateixa feina |
| Restriccions verificades (R1–R5) | 5 / 5 (`OK`) | 5 / 5 (`OK`) | Cap incompliment |
| Energia incremental de les tasques | 1,6855 kWh | 1,6855 kWh | 0,0000 kWh |
| Energia total estimada (amb repòs) | 6,8311 kWh | 6,8311 kWh | 0,0000 kWh |
| **Cost incremental de les tasques** | **0,247871 €** | **0,242564 €** | **-0,005306 € (-2,14 %)** |
| Cost base dels 4 nodes en repòs | 1,000064 € | 1,000064 € | 0,000000 € |
| **Cost total dels servidors (amb repòs)** | **1,247935 €** | **1,242628 €** | **-0,005306 € (-0,43 %)** |
| Utilització mitjana / màxima de capacitat | 14,83 % / 100,00 % | 14,83 % / 100,00 % | Saturació (48 CPU-h) a les 15 h |

### Resum de l'anàlisi de sensibilitat (`resultats/sensibilitat.csv`)

- **Capacitat horària (`C_t`):** amb `12 CPU-h` (1 node) el problema és **no factible** (`168 < 170,83 CPU-h` disponibles entre les 10 h i les 24 h); amb `24`, `36`, `48` i `60 CPU-h` el cost incremental baixa de `0,267738 €` (`+10,38 %`) a `0,250615 €` (`+3,32 %`), **`0,242564 €`** (base) i `0,239612 €` (`-1,22 %`).
- **Longitud de la finestra:** reduir la finestra a `4 h` o `5 h` encareix lleugerament el cost a `0,243735 €` (`+0,48 %`) i `0,243365 €` (`+0,33 %`), mentre que ampliar-la a `8 h` o `10 h` manté el mateix òptim (**`0,242564 €`**) perquè les tasques ja arriben majoritàriament prop de les hores més barates disponibles abans del pic vespertí.
