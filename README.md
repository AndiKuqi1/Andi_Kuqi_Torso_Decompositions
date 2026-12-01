# Torso Decompositions

**Projekt në Dizajnimin dhe Analizën e Algoritmeve** · Andi Kuqi
Problemi vjen nga konkursi [ESA SpOC 3 — Torso Decompositions](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About).
Përshkrimi zyrtar i plotë: [docs/PROBLEM.md](docs/PROBLEM.md).

<!-- vsi:status:start -->
**Progress / Progresi:** `████████████░░░░ 75%  (15/20)`  
**Next step / Hapi i radhës:** Improvement method (local search / simulated annealing / tabu)
<!-- vsi:status:end -->

## Problemi me fjalë të thjeshta

Imagjino një festë. Një vijë mes dy mysafirëve do të thotë "këta njihen":

```
   A ─── B
   │     │
   C ─── D ─── E
```

Mysafirët **largohen një nga një**, sipas një radhe që e zgjedhim ne. **Rregulli i vetëm:** kush largohet, i
prezanton me njëri-tjetrin të gjithë të njohurit e tij që janë **ende në festë**. Pra shtohen vija të reja.

Radha **A, B, C, D, E**:

| Hapi | Largohet | Të njohurit në festë | Çfarë ndodh | Numri |
|---|---|---|---|---|
| 1 | A | B, C | B dhe C prezantohen → vijë e re **B─C** | 2 |
| 2 | B | C, D | njihen tashmë | 2 |
| 3 | C | D | vetëm një | 1 |
| 4 | D | E | vetëm një | 1 |
| 5 | E | askush | – | 0 |

- **Numri** (në libra: *out-degree*) = sa të njohur kishte në festë kur u largua.
- **Gjerësia** (*width*) = numri më i madh në tabelë. Këtu: **2**.
- Nëse **D largohet i pari**, ai ka 3 të njohur (B, C, E) dhe shton 3 vija → gjerësia **3**. **Radha ka rëndësi.**

**Torso:** zgjedhim edhe një numër `t`. Mysafirët e parë `t` janë "falas" (nuk numërohen). Numërohen vetëm të
tjerët, dhe ky grup quhet **torso**. Duam dy gjëra që shkojnë kundër njëra-tjetrës:

1. sa më **pak** mysafirë falas (torso e madhe);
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
| **2 · Grafet e ESA** | Zgjidh grafin dhe algoritmin, shtyp ▶ Fillo. Çdo kulm shfaqet si shtyllë (lartësia = numri i tij); vija e gjelbër `t` tërhiqet me maus. Poshtë: krahasimi i algoritmeve dhe butoni që i kontrollon zgjidhjet me programin **zyrtar** të ESA. |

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
│   │   └── archive.py        ruajtja e kompromiseve më të mira
│   ├── gui/                APLIKACIONI: party_tab.py (festa), graphs_tab.py (grafet), theme.py
│   └── run.py              eksperimenti: çdo algoritëm × çdo graf → results/
├── tests/                  testet (451)
├── docs/                   udhëzuesi PDF, problemi, kërkesat, vendimet, grafikët
└── tools/vsi/              libraria ime ndihmëse (matja, grafikët), jo pjesë e algoritmeve
```

## Raporti

### 1. Problemi

Hyrja është një graf me `n` kulme (mysafirët) dhe `m` skaje (njohjet). Zgjidhja është
`x = [p1, …, pn, t]`: një radhë e të gjitha kulmeve plus numri `t`.

- Kur largohet (*eliminohet*) kulmi `v`, fqinjët e tij që janë ende aty lidhen të gjithë mes vete
  (**skajet fill**). Numri i tyre është **out-degree** i `v`.
- **Torso** = kulmet në pozitat `t … n−1`. **Gjerësia** = out-degree më i madh brenda torsos.
- Rregull zyrtar: nëse ndonjë kulm ka out-degree **mbi 500**, zgjidhja merr gjerësinë 501 (e pavlefshme).

Shembulli zyrtar `x = [0,1,2,4,5,3,6,8,9,7, 6]` jep torso `[6, 8, 9, 7]` dhe gjerësi 2. Ky është testi i parë
i programit tonë, dhe skeda 1 e aplikacionit e luan hap pas hapi.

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

#### 4.5 Kufijtë e poshtëm (`src/torso/bounds.py`)

- **Degeneracia:** fshi vazhdimisht kulmin me më pak fqinj dhe mbaj mend numrin më të madh që pe. Arsyeja: në
  grupin ku secili ka ≥ k fqinj, kushdo që largohet i pari nga ai grup ka ende ≥ k fqinj, për çdo radhë.
- **Minor-min-width:** njësoj, por kulmi **bashkohet** me një fqinj në vend që të fshihet. Kjo jep kufi më të fortë.

#### 4.6 Zgjedhja e 20 zgjidhjeve

Nga të gjitha kompromiset, zgjedhim 20 herë atë që e rrit më shumë hipervëllimin.

#### 4.7 Kompleksiteti: rasti më i mirë dhe më i keq

`n` = kulme, `m` = skaje, `k = 500`, `R` = radhë të provuara brenda kohës, `I` = sa herë u përmirësua
rezultati, `A` = sa kompromise ka arkivi (≤ n + 1), `F` = vija të shtuara.

| Algoritmi | Koha: më e mira | Koha: më e keqja | Memoria |
|---|---|---|---|
| Provo të gjitha radhët | `n! · (n+m) · n/64` | i njëjti | `n · n/64` |
| Gjerësia: versioni i thjeshtë | `n + m` (pemë) | `n³` (klika të mëdha) | `n + m` … `n²` |
| Gjerësia: versioni i shpejtë | `(n + m) · n/64` | **i njëjti** | `n · n/64` (≈ 0,7 MB për grafin e madh) |
| Random search | `R ·` versioni i shpejtë | i njëjti | `n · n/64 + I · n` |
| Min-degree greedy | `n log n` (pemë) | `n³` pa kufi; **`m + n·k² + n·k·log n`** me kufirin 500 | `n + m + F` … `n²` |
| Weighted greedy | `R ·` min-degree | `R ·` min-degree | si min-degree `+ I · n` |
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
<!-- TODO (bashkë): kompjuteri, koha për algoritëm, seeds, metrikat. -->

### 7. Rezultatet

| Grafi | Random | Min-degree | Weighted greedy (yni) | Kufiri i poshtëm |
|---|--:|--:|--:|--:|
| I vogël: gjerësia (t = 0) | 67 | 20 | **19** | 5 |
| I mesëm: gjerësia (t = 0) | asnjë e vlefshme | 285 | **276** | 41 |
| I madh: gjerësia (t = 0) | asnjë e vlefshme | **499** | **499** | 499 → **optimale** |

Tabela e plotë më poshtë mbushet automatikisht nga `python tasks.py report`.

<!-- vsi:results:start -->
_Generated by VSI on 2026-11-30 from `results/metrics.csv`._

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

![front_large-graph](docs/figures/front_large-graph.png)
![front_medium-graph](docs/figures/front_medium-graph.png)
![front_small-graph](docs/figures/front_small-graph.png)
![quality_hypervolume_pct](docs/figures/quality_hypervolume_pct.png)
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
- **Asistent AI (Claude Code):** ndihmë në shkrimin e kodit, të testeve, të aplikacionit dhe të këtij README.
- **Puna ime:** zgjedhja dhe kuptimi i algoritmeve, analiza, eksperimentet dhe përfundimet.
