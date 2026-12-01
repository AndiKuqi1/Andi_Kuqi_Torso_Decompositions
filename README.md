# Torso Decompositions

**Projekt në lëndën Dizajni dhe Analiza e Algoritmeve** · Andi Kuqi
Problemi vjen nga konkursi [ESA SpOC 3 — Torso Decompositions](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About).
Përshkrimi zyrtar i plotë: [docs/PROBLEM.md](docs/PROBLEM.md).

<!-- vsi:status:start -->
**Progress / Progresi:** `███████████████░ 95%  (19/20)`  
**Next step / Hapi i radhës:** Defense preparation: can explain every algorithm and design decision
<!-- vsi:status:end -->

## Problemi me fjalë të thjeshta

Kemi një graf: **kulme** (0–4) dhe **brinjë** (vijat mes tyre):

```
   0 ─── 1
   │     │
   2 ─── 3 ─── 4
```

Kulmet i **eliminojmë një nga një**, sipas një radhe që e zgjedhim ne. **Rregulli i vetëm:** kur eliminohet një
kulm, të gjithë **fqinjët e tij që kanë mbetur** lidhen me njëri-tjetrin. Pra shtohen brinjë të reja.

Radha **0, 1, 2, 3, 4**:

| Hapi | Eliminohet | Fqinjët që kanë mbetur | Çfarë ndodh | Out-degree |
|---|---|---|---|---|
| 1 | 0 | 1, 2 | 1 dhe 2 lidhen → brinjë e re **1─2** | 2 |
| 2 | 1 | 2, 3 | janë të lidhur tashmë | 2 |
| 3 | 2 | 3 | vetëm një | 1 |
| 4 | 3 | 4 | vetëm një | 1 |
| 5 | 4 | asnjë | – | 0 |

- **Out-degree** = sa fqinjë kishte kulmi kur u eliminua.
- **Gjerësia** (*width*) = out-degree më i madh në tabelë. Këtu: **2**.
- Nëse **3 eliminohet i pari**, ai ka 3 fqinjë (1, 2, 4) dhe shton 3 brinjë → gjerësia **3**. **Radha ka rëndësi.**

**Torso:** zgjedhim edhe një numër `t`. Kulmet e para `t` janë "falas" (nuk numërohen). Numërohen vetëm të
tjerat, dhe ky grup quhet **torso**. Duam dy gjëra që shkojnë kundër njëra-tjetrës:

1. sa më **pak** kulme falas (torso e madhe);
2. gjerësi sa më e **vogël**.

Prandaj nuk ka një përgjigje të vetme, por një listë **kompromisesh** (p.sh. "0 falas → gjerësia 19,
50 falas → gjerësia 10"). ESA e vlerëson listën me **hipervëllimin**: sa më i madh, aq më mirë. Dorëzohen deri
në 20 zgjidhje.

**Detyra:** grafet e ESA kanë 1 357, 1 399 dhe 2 426 kulme. Radhët e mundshme janë `n!`, shumë më tepër se
atomet në univers, kështu që i kërkojmë me algoritme të zgjuara.

## Si ta nisësh

```
python -m venv .venv
.venv\Scripts\activate            (macOS / Linux: source .venv/bin/activate)
python tasks.py setup             paketat
python tasks.py data              tre grafet zyrtare + vlerësuesi zyrtar i ESA
python app.py                     aplikacioni   (në Windows mjafton dy-klik te Torso.bat)
```

Të tjera: `python tasks.py test` (testet), `python tasks.py run --budget 30` (eksperimenti i plotë),
`python tasks.py plots`, `python tasks.py report`.

### Aplikacioni

| Skeda | Çfarë tregon |
|---|---|
| **1 · Si funksionon** | Një graf i vogël me kulmet 0–4, si animacion: zgjidh radhën, shtyp ▶ Fillo. Kulmi që eliminohet shkëlqen, brinjët e reja "rriten", out-degree i tij del si kartë. Kutia "Kompleksiteti" tregon për çdo hap kohën, pastaj hapësirën, dhe nëse hapi është best apo worst case. Kliko një kartë për ta parë përsëri atë hap. |
| **2 · Grafet e ESA** | Zgjidh grafin dhe algoritmin, shtyp ▶ Fillo. Çdo kulm shfaqet si shtyllë (lartësia = out-degree i tij); vija e gjelbër `t` tërhiqet me maus. Poshtë: krahasimi i algoritmeve dhe butoni që i kontrollon zgjidhjet me programin **zyrtar** të ESA. |

**Udhëzuesi për studim:** [docs/Udhezuesi_Torso.pdf](docs/Udhezuesi_Torso.pdf), i gjithë problemi, algoritmet,
kompleksitetet dhe pyetjet e mundshme me përgjigje.

## Struktura

```
├── app.py, Torso.bat       hape aplikacionin
├── tasks.py                komandat: test, run, plots, report
├── src/
│   ├── torso/              PROBLEMI
│   │   ├── graph.py          leximi i grafit
│   │   ├── evaluator.py      llogaritja e gjerësisë (e thjeshtë + e shpejtë me bitset)
│   │   ├── bounds.py         kufijtë e poshtëm
│   │   └── problem.py, official.py
│   ├── algorithms/         ALGORITMET
│   │   ├── random_search.py  baseline
│   │   ├── greedy.py         min_degree + weighted_greedy
│   │   ├── local_search.py   përmirësimi (local search)
│   │   └── archive.py        ruajtja e kompromiseve më të mira
│   ├── gui/                APLIKACIONI: party_tab.py (si funksionon), graphs_tab.py (grafet), theme.py
│   └── run.py              eksperimenti: çdo algoritëm × çdo graf → results/
├── tests/                  testet (478)
├── docs/                   udhëzuesi PDF, problemi, kërkesat, vendimet, grafikët
└── tools/vsi/              libraria ime ndihmëse (matja, grafikët), jo pjesë e algoritmeve
```

## Raporti

### 1. Problemi

Hyrja është një graf me `n` kulme dhe `m` brinjë. Zgjidhja është
`x = [p1, …, pn, t]`: një radhë e të gjitha kulmeve plus numri `t`.

- Kur eliminohet kulmi `v`, fqinjët e tij që janë ende aty lidhen të gjithë mes vete
  (**brinjët fill**). Numri i tyre është **out-degree** i `v`.
- **Torso** = kulmet në pozitat `t … n−1`. **Gjerësia** = out-degree më i madh brenda torsos.
- Rregull zyrtar: nëse ndonjë kulm ka out-degree **mbi 500**, zgjidhja merr gjerësinë 501 (e pavlefshme).

Shembulli zyrtar `x = [0,1,2,4,5,3,6,8,9,7, 6]` jep torso `[6, 8, 9, 7]` dhe gjerësi 2. Ky është testi i parë
i programit tonë.

### 2. Pse është problem i vështirë

Kur `t = 0` (askush falas), gjerësia më e vogël e mundshme quhet **treewidth** i grafit. Të vendosësh nëse
treewidth ≤ k është **NP-complete** (Arnborg, Corneil, Proskurowski, 1987). Pra problemi ynë është NP-i vështirë
që në rastin më të thjeshtë. Prandaj përdorim:

- **heuristika** (greedy), që gjejnë shpejt zgjidhje të mira;
- **kufij të poshtëm**, që tregojnë "askush nuk mund të bëjë më mirë se X". Kur zgjidhja jonë = X, ajo është
  e vërtetuar optimale.

> Pyetje e mundshme: "A nuk ka algoritëm linear (Bodlaender) për k fiks?" Po, teorikisht. Por konstantja e tij
> rritet super-eksponencialisht me k, dhe për k = 500 është e papërdorshme.

### 3. Strukturat e të dhënave

| Ku | Struktura | Pse |
|---|---|---|
| Grafi | listë fqinjësh `list[set[int]]` | "a janë fqinj?" në `O(1)` |
| Llogaritja e shpejtë e gjerësisë | **bitset** për çdo kulm (`int` i Python-it) | 64 fqinj përpunohen me një veprim |
| Greedy | **heap** (radhë me prioritet) | kulmi me më pak fqinj gjendet në `O(log n)` |
| Arkivi | lista e kompromiseve më të mira `(gjerësia, t)` | mbajmë vetëm ato që s'i mund askush |

### 4. Algoritmet

**Truku që përdorin të gjithë:** kur llogarisim numrat (out-degree) e një radhe një herë, marrim gjerësinë për
**çdo** `t` njëherësh: është thjesht numri më i madh nga pozita `t` e tutje. Pra një radhë jep `n` kompromise,
jo një.

#### 4.1 Llogaritja e gjerësisë (`src/torso/evaluator.py`)

Kemi dy versione që japin gjithmonë të njëjtin rezultat (e kontrollojnë testet):

1. **I thjeshtë:** luan lojën fjalë për fjalë: shton vijat një nga një.
2. **I shpejtë:** çdo kulm mban fqinjët e tij të mëvonshëm si **bitset**. Kur largohet, nuk i lidh të gjithë
   fqinjët mes vete. Ia kalon listën vetëm fqinjit të parë që do të largohet pas tij (**"prindi"**). Lidhjet e
   tjera do të krijohen gjithsesi kur të largohet prindi.

```
R[i] ← bitset i fqinjëve të mëvonshëm të kulmit në pozitën i
për i = 0 … n−1:
    d[i] ← sa bit ka R[i]                  ; numri (out-degree)
    nëse d[i] > 500: ndalo, e pavlefshme
    p ← biti më i vogël në R[i]            ; prindi
    R[p] ← R[p] OR (R[i] pa p)             ; një veprim i vetëm
```

Rezultati përputhet me programin **zyrtar** të ESA në të tre grafet.

#### 4.2 Random search (`src/algorithms/random_search.py`)

Provon radhë krejt të rastit derisa mbaron koha. Shërben vetëm për krahasim. Në grafet e mesëm dhe të madh
**asnjë** radhë e rastit nuk mbetet nën 500, dhe kjo tregon pse duhet një strategji.

#### 4.3 Min-degree greedy (`src/algorithms/greedy.py`)

**Ideja:** çdo hap largon kulmin që ka **më pak** fqinj tani. Numri i tij mbetet i vogël, dhe shtohen pak vija.

```
sa ka kulme:
    v ← kulmi me më pak fqinj               (heap)
    lidh fqinjët e v mes vete, fshi v
    përditëso numrin e fqinjëve të tij
```

#### 4.4 Weighted greedy, varianti ynë (`src/algorithms/greedy.py`)

**Ideja:** si 4.3, por pikët janë `fqinjët tani + α · fqinjët në fillim`. Kulmet që në fillim kishin shumë fqinj
("qendrat") mbahen më gjatë, sepse ato mbledhin shumë vija të reja. Provojmë disa vlera `α` dhe barazime të
rastit derisa mbaron koha, dhe mbajmë më të mirat.

#### 4.5 Local search, metoda e përmirësimit (`src/algorithms/local_search.py`)

**Ideja:** greedy ndërton një radhë të mirë, por nuk e ndryshon kurrë një vendim. Local search e merr radhën më
të mirë të greedy-t dhe e ndryshon **pak nga pak**: e nxjerr **një** kulm nga radha dhe e vendos në një pozitë
tjetër. Nëse radha nuk bëhet më e keqe, ndryshimin e mbajmë. Përndryshe e hedhim.

- **Cili kulm lëviz?** Gjysmën e herëve kulmi me out-degree më të madh (ai që vendos gjerësinë), dhe e
  çojmë **më vonë**, ku i kanë mbetur më pak fqinjë. Gjysmën tjetër, një kulm i rastit në një vend të rastit.
- **Kur është më e mirë?** Krahasojmë fillimisht hipervëllimin e kurbës së radhës, pastaj, nëse ky është i
  barabartë, shumën e `d²` (më pak punë). Pranojmë edhe "të barabartë", që radha të mos ngecë.

```
radha ← më e mira nga weighted greedy (40 % e kohës)
sa ka kohë:
    (i, j) ← (kulmi me out-degree më të madh, pozitë më vonë)   ose   (i rastit, i rastit)
    e re ← radha me kulmin nga pozita i te pozita j
    nëse pikët(e re) ≥ pikët(radha):  radha ← e re;  shtoje në arkiv
```

Çdo lëvizje kushton një llogaritje me bitset, `Θ((n + m) · n/64)`. Rasti më i mirë është i njëjtë me më të
keqin, sepse llogaritja e simulon gjithmonë të gjithë radhën.

#### 4.6 Kufijtë e poshtëm (`src/torso/bounds.py`)

- **Degeneracia:** fshi vazhdimisht kulmin me më pak fqinj dhe mbaj mend numrin më të madh që pe. Arsyeja: në
  grupin ku secili ka ≥ k fqinj, kushdo që largohet i pari nga ai grup ka ende ≥ k fqinj, për çdo radhë.
- **Minor-min-width:** njësoj, por kulmi **bashkohet** me një fqinj në vend që të fshihet. Kjo jep kufi më të fortë.

#### 4.7 Zgjedhja e 20 zgjidhjeve

Nga të gjitha kompromiset, zgjedhim 20 herë atë që e rrit më shumë hipervëllimin.

#### 4.8 Kompleksiteti: rasti më i mirë dhe më i keq

`n` = kulme, `m` = skaje, `k = 500`, `R` = radhë (ose lëvizje) të provuara brenda kohës, `I` = sa herë u përmirësua
rezultati, `A` = sa kompromise ka arkivi (≤ n + 1), `F` = vija të shtuara.

| Algoritmi | Koha: më e mira | Koha: më e keqja | Memoria |
|---|---|---|---|
| Provo të gjitha radhët | `n! · (n+m) · n/64` | i njëjti | `n · n/64` |
| Gjerësia: versioni i thjeshtë | `n + m` (pemë) | `n³` (klika të mëdha) | `n + m` … `n²` |
| Gjerësia: versioni i shpejtë | `(n + m) · n/64` | **i njëjti** | `n · n/64` (≈ 0,7 MB për grafin e madh) |
| Random search | `R ·` versioni i shpejtë | i njëjti | `n · n/64 + I · n` |
| Min-degree greedy | `n log n` (pemë) | `n³` pa kufi; **`m + n·k² + n·k·log n`** me kufirin 500 | `n + m + F` … `n²` |
| Weighted greedy | `R ·` min-degree | `R ·` min-degree | si min-degree `+ I · n` |
| Local search | greedy + `R ·` versioni i shpejtë | i njëjti | `n · n/64 + I · n` |
| Degeneracia | `(n + m) log n` | `(n + m) log n` | `n + m` |
| Minor-min-width | `n log n` (pemë) | `(n + m log n) · log n` | `n + m` |
| Arkivi (shtimi i një radhe) | `n` | `n log n` | ruan radhën vetëm kur përmirëson |

Arsyetimi i plotë për çdo rresht, me shembujt kur ndodh rasti më i mirë dhe më i keq, është te
[udhëzuesi PDF](docs/Udhezuesi_Torso.pdf), kapitulli 5.

**Me fjalë:**

- **Provo të gjitha:** `1357!` ka 3 664 shifra. E pamundur.
- **Versioni i thjeshtë:** kur largohet kulmi me `d` fqinj, i lidh të gjithë me të gjithë, pra `d²` punë. Për
  radhë të mirë `d` është i vogël; për radhë të keqe `d` arrin qindra, dhe puna shkon deri në `n³`.
- **Versioni i shpejtë:** çdo hap është një OR mbi `n` bit (`n/64` fjalë kompjuteri), cilado qoftë radha. Prandaj
  rasti më i mirë = rasti më i keq.
- **Greedy:** kufiri 500 do të thotë që askush nuk largohet me mbi 500 fqinj, kështu çdo hap kushton të shumtën
  500². Rasti më i keq bëhet linear në `n`.

### 5. Optimizimet

- Një llogaritje → `n` kompromise (truku i seksionit 4), jo një.
- Llogaritja ndalon sapo një numër kalon 500.
- Versioni me bitset (4.1).
- Arkivi ruan vetëm radhët që përmirësojnë rezultatin.
- Kufiri i poshtëm tregon kur s'ka më kuptim të kërkosh (grafi i madh: 499 = 499).

### 6. Metodologjia eksperimentale

- **Kompjuteri:** Intel Core i7-7700HQ (2,8 GHz), 16 GB RAM, Windows 10, Python 3.14.
- **Komanda:** `python tasks.py run`, pra çdo algoritëm × çdo graf, **10 sekonda** për secilin (`--budget 10`),
  `seed = 0` (i njëjti për të gjithë, që rezultatet të përsëriten).
- **Metrikat:** hipervëllimi (%) i 20 zgjidhjeve, ashtu siç e llogarit ESA; gjerësia me `t = 0`; koha; memoria
  maksimale (me `tracemalloc`); sa radhë (ose lëvizje) u vlerësuan.
- **Verifikimi:** çdo skedar dorëzimi i kontrolluar me programin **zyrtar** të ESA: 20/20 vektorë japin të njëjtat
  vlera, në të tre grafet.
- Shënim: `tracemalloc` e ngadalëson Python-in, prandaj në eksperiment algoritmet provojnë më pak radhë sesa
  në aplikacion. Kjo vlen njësoj për të gjithë, pra krahasimi mbetet i drejtë.

### 7. Rezultatet

| Grafi | Random | Min-degree | Weighted greedy (yni) | Local search | Kufiri i poshtëm |
|---|--:|--:|--:|--:|--:|
| I vogël: gjerësia (t = 0) | 67 | 20 | **19** | 20 | 5 |
| I mesëm: gjerësia (t = 0) | asnjë e vlefshme | 285 | **276** | 279 | 41 |
| I madh: gjerësia (t = 0) | asnjë e vlefshme | **499** | **499** | **499** | 499 → **optimale** |
| I vogël: hipervëllimi | 95,75 % | 98,54 % | **98,61 %** | 98,54 % | |
| I mesëm: hipervëllimi | 0 % | 81,60 % | **82,13 %** | 81,95 % | |
| I madh: hipervëllimi | 0 % | **81,44 %** | **81,44 %** | **81,44 %** | |

Tabela e plotë më poshtë mbushet automatikisht nga `python tasks.py report`.

<!-- vsi:results:start -->
_Generated by VSI on 2026-12-01 from `results/metrics.csv`._

| instance | algorithm | seconds | peak_mb | evaluated | pruned | pruned_pct | n | fitness | hypervolume_pct | width_full_graph | solutions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| small-graph | random_search | 10.04 | 1.458 | 557 | 0 | 0 | 1357 | 95.75 | 95.75 | 67 | 20 |
| small-graph | min_degree | 0.0538 | 0.847 | 1 | 0 | 0 | 1357 | 98.54 | 98.54 | 20 | 20 |
| small-graph | weighted_greedy | 10.01 | 0.996 | 269 | 0 | 0 | 1357 | 98.61 | 98.61 | 19 | 20 |
| small-graph | local_search | 10.01 | 0.989 | 425 | 0 | 0 | 1357 | 98.54 | 98.54 | 20 | 20 |
| medium-graph | random_search | 10.02 | 0.367 | 308 | 0 | 0 | 1399 | 0 | 0 |  | 0 |
| medium-graph | min_degree | 0.8344 | 7.119 | 1 | 0 | 0 | 1399 | 81.6 | 81.6 | 285 | 20 |
| medium-graph | weighted_greedy | 10.2 | 8.75 | 11 | 0 | 0 | 1399 | 82.13 | 82.13 | 276 | 20 |
| medium-graph | local_search | 10.17 | 8.731 | 120 | 0 | 0 | 1399 | 81.95 | 81.95 | 279 | 20 |
| large-graph | random_search | 10.45 | 0.902 | 20 | 0 | 0 | 2426 | 0 | 0 |  | 0 |
| large-graph | min_degree | 5.078 | 24.75 | 1 | 0 | 0 | 2426 | 81.44 | 81.44 | 499 | 20 |
| large-graph | weighted_greedy | 10.78 | 26.57 | 2 | 0 | 0 | 2426 | 81.44 | 81.44 | 499 | 20 |
| large-graph | local_search | 10.37 | 26.53 | 10 | 0 | 0 | 2426 | 81.44 | 81.44 | 499 | 20 |

![front_large-graph](docs/figures/front_large-graph.png)
![front_medium-graph](docs/figures/front_medium-graph.png)
![front_small-graph](docs/figures/front_small-graph.png)
![quality_hypervolume_pct](docs/figures/quality_hypervolume_pct.png)
![scaling_seconds](docs/figures/scaling_seconds.png)
<!-- vsi:results:end -->

### 8. Krahasimi dhe shkallëzimi (teoria kundrejt matjeve)

**Krahasimi i algoritmeve**

- **Random** nuk gjen asnjë zgjidhje të vlefshme te grafi i mesëm dhe i madh: radhët e rastit e kalojnë
  shpejt kufirin 500. Kjo tregon pse duhet një strategji.
- **Weighted greedy** është më i miri: 20 → 19 te grafi i vogël dhe 285 → 276 te i mesmi.
- **Local search**, me të njëjtën kohë, del pak më keq se weighted greedy (279 kundrejt 276). Ai ia lë greedy-t
  vetëm 40 % të kohës, kështu bën më pak rifillime, dhe një lëvizje e vetme rrallë e ul maksimumin te
  "bërthama" e dendur në fund të radhës. Por starti i tij nuk përkeqësohet kurrë. **Përfundimi:** te këto grafe,
  koha shfrytëzohet më mirë me shumë rifillime greedy sesa me ndryshime të vogla mbi një radhë.
- **Grafi i madh:** të tre metodat e mira japin 499 = kufiri i poshtëm. Pra rezultati është **optimal**.

**Shkallëzimi: vlerësuesi bitset**

Teoria: `Θ((n + m) · n/64)`. Kur `m ≈ 4n`, kjo është `Θ(n²)`, pra **×4** kur `n` dyfishohet. E matëm në
grafe të rastit me `m = 4n` dhe radhë të rastit:

| n | 500 | 1 000 | 2 000 | 4 000 | 8 000 |
|---|--:|--:|--:|--:|--:|
| koha | 0,8 ms | 1,9 ms | 4,1 ms | 14,8 ms | 46 ms |
| herë më shumë | | ×2,2 | ×2,2 | ×3,6 | ×3,1 |

Për `n` të vogël rritja është rreth ×2, pra si lineare. Arsyeja: një OR mbi `n/64` fjalë është shumë i shpejtë
dhe koha dominohet nga kostoja fikse e Python-it për çdo veprim. Kur `n ≥ 4 000`, `n/64` fjalët fillojnë të
ndihen dhe rritja i afrohet ×4, siç parashikon teoria.

**Shkallëzimi: min-degree greedy**

| Grafi | n | m | Gjerësia | Koha |
|---|--:|--:|--:|--:|
| I vogël | 1 357 | 2 280 | 20 | 0,05 s |
| I mesëm | 1 399 | 13 799 | 285 | 0,83 s |
| I madh | 2 426 | 253 895 | 499 | 5,1 s |

Grafi i vogël dhe i mesmi kanë pothuajse të njëjtin `n`, por koha ndryshon **16 herë**. Kjo përputhet me
teorinë `O(n + m + Σ d² + (m + F) log n)`: koha varet nga `d` (sa fqinjë ka kulmi kur eliminohet), jo nga `n`.
Gjerësia 285 kundrejt 20 do të thotë `d²` shumë më i madh.

### 9. Kufizimet dhe puna e ardhshme

- Te grafi i vogël dhe i mesëm ka ende hendek mes zgjidhjes dhe kufirit të poshtëm (19 kundrejt 5, 276 kundrejt
  41). Nuk dimë sa larg jemi nga optimumi: ose zgjidhja mund të përmirësohet, ose kufiri është i dobët.
- Local search e vlerëson çdo lëvizje nga e para, `Θ((n + m) · n/64)`. Një **vlerësim inkremental**, që rillogarit
  vetëm nga pozita e ndryshuar, do lejonte shumë më shumë lëvizje.
- **Simulated annealing** (pranon herë pas here edhe më keq) mund të dalë nga "rrafshnalta" ku ngec hill climbing.
- Kufij më të fortë të poshtëm (p.sh. *contraction degeneracy* me strategji të tjera) do e ngushtonin hendekun.
- Python është i ngadaltë për cikle. Një version në C++ do provonte shumë më tepër radhë brenda së njëjtës kohë.

### 10. Përfundimet

- Problemi është NP-i vështirë, sepse rasti `t = 0` është treewidth. Prandaj përdorëm heuristika dhe kufij të
  poshtëm.
- Dy ide e bënë kërkimin të shpejtë: **një radhë jep `n` kompromise** (maksimumi i "bishtit"), dhe
  **vlerësuesi bitset** me argumentin e prindit.
- **Weighted greedy** (varianti ynë) dha rezultatet më të mira. Te grafi i madh arritëm **optimumin e vërtetuar**
  (499 = kufiri i poshtëm).
- Local search funksionon, por me të njëjtën kohë nuk e mund weighted greedy-n me rifillime. Ky është rezultat
  i vlefshëm: tregon që, për këto grafe, larmia e radhëve vlen më shumë se përmirësimi i një radhe të vetme.
- Programi ynë dhe programi zyrtar i ESA japin të njëjtat vlera për çdo zgjidhje të dorëzuar.

### Mjetet e përdorura
- **VSI** (https://github.com/andikuqi/vsi, libraria ime): struktura fillestare, shkarkimi i të dhënave, matja
  (koha, memoria), ekzekutimi i eksperimenteve, grafikët dhe tabela automatike e rezultateve.
- **Asistent AI (Claude Code):** ndihmë në shkrimin e kodit, të testeve, të aplikacionit dhe të këtij README.
- **Puna ime:** zgjedhja dhe kuptimi i algoritmeve, analiza, eksperimentet dhe përfundimet.
