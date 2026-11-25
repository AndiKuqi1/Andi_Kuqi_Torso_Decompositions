# Torso Decompositions

**Projekt në Dizajnimin dhe Analizën e Algoritmeve** · Andi Kuqi
Problemi: [ESA SpOC 3 — Torso Decompositions](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About) ·
përshkrimi i plotë: [docs/PROBLEM.md](docs/PROBLEM.md)

<!-- vsi:status:start -->
**Progress / Progresi:** `████████████░░░░ 75%  (15/20)`  
**Next step / Hapi i radhës:** Improvement method (local search / simulated annealing / tabu)
<!-- vsi:status:end -->

## Si ta nisësh

```
python -m venv .venv
.venv\Scripts\activate            (macOS / Linux: source .venv/bin/activate)
python tasks.py setup             paketat
python tasks.py data              tre grafet zyrtare + vlerësuesi zyrtar i ESA
python app.py                     aplikacioni   (në Windows mjafton dy-klik te Torso.bat)
```

Komanda të tjera: `python tasks.py test` (testet), `python tasks.py run --budget 30` (eksperimenti i plotë),
`python tasks.py plots`, `python tasks.py report`, `python tasks.py check`.

### Aplikacioni

| Skeda | Çfarë tregon |
|---|---|
| **1 · Si funksionon** | Loja e eliminimit hap pas hapi në një graf të vogël: skajet fill, out-degree, torso, gjerësia. |
| **2 · Algoritmi në grafet reale** | Zgjidh grafin dhe algoritmin; fronti Pareto rritet live; kufiri i poshtëm vërteton optimalitetin. |
| **3 · Krahasimi** | Të gjithë algoritmet × të gjitha grafet: tabela dhe frontet. |
| **4 · Verifikimi** | Hap një skedar submission dhe e rivlerëson me vlerësuesin tonë dhe me atë **zyrtar** të ESA. |

## Struktura

```
├── app.py, Torso.bat     aplikacioni (GUI)
├── tasks.py              komandat e projektit
├── src/
│   ├── torso/            PROBLEMI: leximi i grafit, vlerësuesi, kufijtë e poshtëm, vlerësuesi zyrtar
│   ├── algorithms/       ALGORITMET: random_search, min_degree, weighted_greedy (+ arkivi Pareto)
│   ├── gui/              aplikacioni (Tkinter + Matplotlib)
│   └── run.py            eksperimenti: çdo algoritëm × çdo graf → results/
├── tests/                testet e korrektësisë
├── docs/                 problemi, kërkesat, vendimet e dizajnit, figurat
└── tools/vsi/            librari ndihmëse (matja, eksperimentet, grafikët) — jo pjesë e algoritmeve
```

`data/`, `official/` dhe `results/` krijohen nga komandat dhe nuk ruhen në git.

## Raporti

### 1. Problemi

Hyrja: një graf `G = (V, E)` me `n` kulme. Zgjidhja: `x = [p1, …, pn, t]`, një **rend eliminimi** i të gjitha
kulmeve dhe një prag `t`.

1. Rendi orienton çdo skaj nga kulmi i hershëm te kulmi i vonë.
2. Kulmet eliminohen me radhë. Kur eliminohet `v`, fqinjët e tij që ende s'janë eliminuar (**out-neighbours**)
   lidhen të gjithë mes vete (**skajet fill**), pastaj `v` fshihet. Numri i tyre është **out-degree** i `v`.
3. **Torso** = kulmet në pozitat `t … n−1`. **Gjerësia** = out-degree më i madh brenda torsos.

Dy objektiva: **madhësia e torsos `n − t` sa më e madhe** dhe **gjerësia sa më e vogël**. Nëse ndonjë kulm ka
out-degree > 500, zgjidhja merr gjerësinë 501. Dorëzohen ≤ 20 zgjidhje; cilësia matet me **hipervëllimin**
(sipërfaqja e dominuar nga pikat `(gjerësia, t)` deri te pika referuese `(n, n)`).

```mermaid
flowchart LR
    G[("Grafi G")] --> X["Rendi p1…pn + pragu t"]
    X --> E["Eliminimi: fqinjët pasues bëhen klikë"]
    E --> D["out-degree i çdo pozite"]
    D --> W["gjerësia = max out-degree në pozitat t…n−1"]
    W --> H(["≤ 20 pika → hipervëllimi"])
```

Shembulli zyrtar (`x = [0,1,2,4,5,3,6,8,9,7, 6]`) jep torso `[6, 8, 9, 7]`, madhësi 4, gjerësi 2. Ky është testi
i parë i vlerësuesit tonë dhe skeda 1 e aplikacionit e luan hap pas hapi.

### 2. Kompleksiteti i problemit

Për `t = 0` torso është i gjithë grafi, dhe gjerësia më e vogël e mundshme mbi të gjitha renditjet është
**treewidth** i grafit (gjerësia e një renditjeje eliminimi). Vendosja nëse treewidth ≤ k është
**NP-complete** (Arnborg, Corneil, Proskurowski, 1987), prandaj problemi ynë është NP-i vështirë që në rastin
`t = 0`. Hapësira e kërkimit është `n! · n` (për grafin e madh `2426! · 2426`), prandaj përdorim heuristika
dhe **kufij të poshtëm** për të ditur sa larg jemi nga optimumi.

> Pyetje e mundshme: "Me kufirin fiks 500, a nuk ekziston algoritëm linear (Bodlaender)?" Teorikisht po, për çdo
> k fiks, por konstantja e tij rritet super-eksponencialisht me k dhe është e papërdorshme për k = 500.
> Problemi i përgjithshëm (k pjesë e hyrjes) mbetet NP-i vështirë.

### 3. Strukturat e të dhënave

| Ku | Struktura | Pse |
|---|---|---|
| Grafi | listë fqinjësie `list[set[int]]` | `O(1)` "a janë fqinj?", bashkimi i fqinjësive në `O(grad)` |
| Vlerësuesi i shpejtë | **bitset** për çdo pozitë (`int` i Python-it) | një veprim OR zëvendëson shtimin e `grad²` skajeve |
| Greedy | **heap** me fshirje "lazy" | kulmi me pikë minimale në `O(log n)` |
| Arkivi | lista e pikave jo-të-dominuara `(gjerësia, t)` | filtrimi Pareto `O(k log k)` |

### 4. Algoritmet

**Vëzhgimi kyç (i përdorur nga të gjithë):** një simulim i një rendi jep out-degree `d[i]` të çdo pozite, prandaj
gjerësia për **çdo** prag `t` është maksimumi i prapashtesës `max(d[t:])`. Pra një rend jep një kurbë të tërë
me `n` kompromise në `O(n)` shtesë, jo një pikë të vetme.

#### 4.1 Vlerësuesi i shpejtë (`src/torso/evaluator.py`)

```
pozita i ← bitset i fqinjëve të mëvonshëm të kulmit p_i
për i = 0 … n−1:
    d[i] ← numri i biteve në R[i]           ; out-degree
    nëse d[i] > 500: kthe "penalitet"
    p ← biti më i vogël në R[i]             ; "prindi" = fqinji pasues më i hershëm
    R[p] ← R[p] OR (R[i] pa p)
```

**Pse është i saktë:** kur eliminohet `i`, fqinjët e tij pasues bëhen klikë. Skajet `p–w` janë pikërisht ato që
shtojmë te `R[p]`. Skajet `w1–w2` mes dy kulmeve të tjera do të krijohen gjithsesi kur eliminohet `p`, sepse
atëherë të dy janë te `R[p]`. **Kompleksiteti:** `O(m + n · n/64)` veprime fjalësh, memoria `O(n²/64)` bit.
Testet tregojnë që jep të njëjtin rezultat si versioni i drejtpërdrejtë (300 grafe të rastit) dhe si
vlerësuesi **zyrtar** i ESA në të tre grafet.

#### 4.2 Random search — baseline (`src/algorithms/random_search.py`)

Renditje uniformisht të rastit (Fisher–Yates) deri sa mbaron koha; çdo renditje i shton arkivit kurbën e saj.
`O(n + simulim)` për iterim. Shërben si pikë krahasimi.

#### 4.3 Min-degree greedy (`src/algorithms/greedy.py`)

```
heap ← të gjitha kulmet sipas gradës aktuale
sa ka kulme:
    v ← kulmi me gradën më të vogël           ; out-degree i v = kjo gradë
    lidh fqinjët e v mes vete (fill), fshi v
    përditëso gradën e fqinjëve në heap
```

Heuristika klasike për treewidth: çdo hap zgjedh kulmin më "të lirë". Koha `O(Σ grad(v)² + F log n)`
(F = numri i skajeve fill), memoria `O(n + m + F)`.

#### 4.4 Weighted greedy — varianti ynë (`src/algorithms/greedy.py`)

Pika e kulmit = `grada aktuale + α · grada origjinale`, me barazime të zgjidhura rastësisht. `α > 0` i shtyn
"qendrat" e grafit origjinal më vonë, sepse ato mbledhin shumë skaje fill. Algoritmi provon me radhë disa α
dhe barazime të ndryshme deri sa mbaron koha, dhe çdo renditje e shton kurbën e saj në arkiv. Kompleksiteti
për një renditje është si te 4.3.

#### 4.5 Kufijtë e poshtëm (`src/torso/bounds.py`)

- **Degeneracia:** fshi vazhdimisht kulmin me gradë minimale; grada më e madhe e parë. Në nëngrafin ku çdo kulm ka
  gradë ≥ k, kulmi i parë që eliminohet ka ende ≥ k fqinjë, pra out-degree ≥ k për çdo rend.
- **Minor-min-width:** njësoj, por kulmi bashkohet (kontraktohet) me fqinjin me gradë minimale. Kontraktimi jep
  një minor, dhe treewidth nuk rritet te minorët.

Kur gjerësia e gjetur për `t = 0` është e barabartë me kufirin, ajo pikë është **e vërtetuar optimale**.

#### 4.6 Zgjedhja e ≤ 20 zgjidhjeve

Nga arkivi zgjedhim me lakmi (greedy) pikën që shton më shumë hipervëllim, 20 herë.

### 5. Reduktimi i hapësirës / optimizimet

- Një simulim → `n` kompromise (vëzhgimi kyç më sipër), jo një.
- Simulimi ndalon sapo një out-degree kalon 500 (renditja s'vlen më).
- Vlerësuesi me bitset: shih 4.1.
- Kufiri i poshtëm na tregon kur nuk ia vlen të kërkojmë më (grafi i madh: 499 = 499).

### 6. Metodologjia eksperimentale
<!-- TODO (bashkë): kompjuteri, koha për algoritëm, seeds, metrikat. -->

### 7. Rezultatet
<!-- The block below is filled automatically by `python tasks.py report`. Write your analysis after it. -->
<!-- vsi:results:start -->
_Generated by VSI on 2026-11-25 from `results/metrics.csv`._

| instance | algorithm | seconds | peak_mb | evaluated | pruned | pruned_pct | n | fitness | hypervolume_pct | width_full_graph | solutions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| small-graph | random_search | 10.05 | 5.548 | 494 | 0 | 0 | 1357 | 95.75 | 95.75 | 67 | 20 |
| small-graph | min_degree | 0.0471 | 0.848 | 1 | 0 | 0 | 1357 | 98.54 | 98.54 | 20 | 20 |
| small-graph | weighted_greedy | 10.05 | 6.399 | 221 | 0 | 0 | 1357 | 98.61 | 98.61 | 19 | 20 |
| medium-graph | random_search | 10.02 | 0.367 | 277 | 0 | 0 | 1399 | 0 | 0 |  | 0 |
| medium-graph | min_degree | 1.005 | 7.12 | 1 | 0 | 0 | 1399 | 81.6 | 81.6 | 285 | 20 |
| medium-graph | weighted_greedy | 11.04 | 8.812 | 11 | 0 | 0 | 1399 | 82.13 | 82.13 | 276 | 20 |
| large-graph | random_search | 10.15 | 0.899 | 16 | 0 | 0 | 2426 | 0 | 0 |  | 0 |
| large-graph | min_degree | 6.34 | 24.75 | 1 | 0 | 0 | 2426 | 81.44 | 81.44 | 499 | 20 |
| large-graph | weighted_greedy | 13.75 | 26.55 | 2 | 0 | 0 | 2426 | 81.44 | 81.44 | 499 | 20 |

![convergence_large-graph](docs/figures/convergence_large-graph.png)
![convergence_medium-graph](docs/figures/convergence_medium-graph.png)
![convergence_small-graph](docs/figures/convergence_small-graph.png)
![front_large-graph](docs/figures/front_large-graph.png)
![front_medium-graph](docs/figures/front_medium-graph.png)
![front_small-graph](docs/figures/front_small-graph.png)
![quality_fitness](docs/figures/quality_fitness.png)
![quality_hypervolume_pct](docs/figures/quality_hypervolume_pct.png)
![quality_n](docs/figures/quality_n.png)
![quality_solutions](docs/figures/quality_solutions.png)
![scaling_evaluated](docs/figures/scaling_evaluated.png)
![scaling_peak_mb](docs/figures/scaling_peak_mb.png)
![scaling_seconds](docs/figures/scaling_seconds.png)
<!-- vsi:results:end -->

### 8. Krahasimi dhe shkallëzimi (teoria kundrejt matjeve)
<!-- TODO -->

### 9. Kufizimet dhe puna e ardhshme
<!-- TODO -->

### 10. Përfundimet
<!-- TODO -->

### Mjetet e përdorura
- **VSI** (https://github.com/andikuqi/vsi, libraria ime): struktura fillestare, shkarkimi i të dhënave, matja
  (koha, memoria), ekzekutimi i eksperimenteve, grafikët dhe tabela automatike e rezultateve.
- **Asistent AI (Claude Code):** ndihmë në shkrimin e kodit, të testeve dhe të aplikacionit.
- **Puna ime:** zgjedhja dhe kuptimi i algoritmeve, analiza, eksperimentet dhe përfundimet.
