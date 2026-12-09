# Dades i preprocessament (component 2)

Des de l’arrel del repositori: instal·lar `numpy pandas matplotlib scipy jupyter tzdata`. El notebook `01_preprocessament.ipynb` genera els tres CSV i els gràfics. Els CSV ja estan preparats per usar-los directament.

Per reproduir el preprocessament, situar els originals a:
- `dades/originals/omie/marginalpdbc_20261126.1` (https://www.omie.es/es/file-access-list)
- `dades/originals/gaia/UniLu-Gaia-2014-2.swf.gz` (https://www.cs.huji.ac.il/labs/parallel/workload/l_unilu_gaia/index.html)

No es redistribueixen els originals al paquet fins a comprovar les condicions d’ús. Revisar també els permisos dels CSV derivats abans de publicar un repositori públic.

Escenari: 30 tasques, 24 franges, 48 CPU-h/franja, sis hores per tasca, e=(172-53,6)/(12·1000) kWh/CPU-h. Els processadors assignats s’utilitzen com a límit individual. Els preus i càrregues provenen de dades reals; capacitat, terminis i energia són hipòtesis/estimacions. L’objectiu és reduir cost, no kWh.
