# Detyra 2: A*, SAT, CSP dhe Metaheuristics

Data e dorëzimit: 03/12/2026

Ky raport shpjegon modelimin, algoritmet, provat e korrektësisë dhe rezultatet
e riprodhueshme. Implementimi përdor vetëm Python 3.10+ dhe standard library.

## Sqarim mbi titullin

A* është teknikë e kërkimit të informuar, megjithëse titulli i detyrës përmban
shprehjen “Uninformed Search Techniques”. Kërkesa për një heuristikë admissible
“bazuar në rezultatet e #2” interpretohet si zgjedhje nga heuristikat e pikës së
dytë të kërkesës së parë. Rezultatet empirike bëjnë krahasimin; admissibility
provohet matematikisht.

## 1. Blocked N-Queens me A*

Specifikimi zyrtar:
https://dtai.cs.kuleuven.be/events/ASP-competition/Benchmarks/BlockedQueens.shtml

Duhet të vendosen N mbretëresha në tabelën N × N. Dy mbretëresha nuk mund të
ndajnë rresht, kolonë ose diagonale dhe asnjëra nuk mund të vendoset në një
katror block(i,j).

### Modelimi i kërkimit

- Gjendja q = (c0, ..., ck-1) ruan kolonën e mbretëreshës në secilin nga k
  rreshtat e parë.
- Gjendja fillestare është tuple bosh.
- Një veprim vendos një mbretëreshë në rreshtin k, në një kolonë legale.
- Çdo veprim ka kosto 1, prandaj g(q) = k.
- Gjendja qëllim ka k = N.
- Një gjendje krasitet nëse një rresht i ardhshëm tashmë nuk ka asnjë kolonë
  legale. Shtimi i mbretëreshave nuk mund ta riparojë atë rresht, ndaj krasitja
  është e sigurt.

Frontier-i i A* është priority queue me f(q) = g(q) + h(q). Në barazim të f,
preferohet gjendja më e thellë.

### Katër heuristikat

1. zero: h0(q) = 0. Është admissible dhe consistent, por A* reduktohet në
   uniform-cost search.
2. remaining: h1(q) = N - k. Është admissible dhe consistent.
3. constrained: h2(q) = N - k + shuma e presionit të rreshtave të ardhshëm,
   ku presioni i një rreshti është (N - options) / N. Jep drejtim më agresiv,
   por mund të mbivlerësojë koston dhe nuk është admissible.
4. blocked-density: h3(q) = N - k + blockedRemaining / N. Edhe kjo mund ta
   tejkalojë koston reale N - k dhe nuk është admissible.

### Heuristika e propozuar admissible

Propozohet remaining. Nga çdo gjendje e zgjidhshme me k mbretëresha, çdo
zgjidhje duhet të kryejë saktësisht N - k veprime. Prandaj h1(q) = h*(q) për
gjendjet e zgjidhshme; për dead ends h*(q) është infinit dhe pabarazia vazhdon
të vlejë. Për një pasardhës q', h1(q) = 1 + h1(q'), prandaj heuristika është
edhe consistent.

### Rezultatet empirike

Instancat N=8, 10 dhe 12 janë deterministike dhe të garantuara si të
zgjidhshme. Numrat janë marrë me node limit 2,000,000.

| N | Heuristika | Generated | Expanded | Pruned |
|---:|---|---:|---:|---:|
| 8 | zero | 386 | 366 | 214 |
| 8 | remaining | 48 | 42 | 31 |
| 8 | constrained | 57 | 21 | 4 |
| 8 | blocked-density | 48 | 42 | 31 |
| 10 | zero | 4,268 | 4,158 | 2,657 |
| 10 | remaining | 83 | 68 | 40 |
| 10 | constrained | 263 | 141 | 77 |
| 10 | blocked-density | 83 | 68 | 40 |
| 12 | zero | 87,936 | 85,867 | 58,829 |
| 12 | remaining | 275 | 251 | 211 |
| 12 | constrained | 786 | 192 | 42 |
| 12 | blocked-density | 275 | 251 | 211 |

Constrained fiton në expanded për N=8 dhe N=12, por nuk ka garanci
optimaliteti nga admissibility. Remaining ul expanded nga 85,867 në 251 për
N=12 dhe është zgjedhja e sigurt e kërkuar.

## 2. Formula SAT për vendosjen e mysafirëve

Le të jetë x(i,t) e vërtetë kur mysafiri i ulet në tavolinën t, për
i = 1..100 dhe t = 1..10.

### Kufizimet

Një tavolinë e vetme për çdo mysafir:

ExactlyOne(x(i,1), ..., x(i,10)), për çdo i.

Saktësisht dhjetë persona në çdo tavolinë:

shuma nga i=1 deri 100 e x(i,t) = 10, për çdo t.

Për çdo çift (i,j) në listën D të personave jokompatibilë:

jo x(i,t) OSE jo x(j,t), për çdo t.

Për çdo çift (i,j) në listën S që duhet të qëndrojë bashkë:

x(i,t) ↔ x(j,t), për çdo t,

që në CNF bëhet çifti i klauzolave
(jo x(i,t) OSE x(j,t)) dhe (jo x(j,t) OSE x(i,t)).

Për gjininë, në secilën tavolinë:

-3 ≤ M(t) - F(t) ≤ 3.

Meqë M(t) + F(t) = 10 dhe diferenca është çift, kjo është ekuivalente me
4 ≤ M(t) ≤ 6 dhe 4 ≤ F(t) ≤ 6.

### Kodimi CNF dhe validimi

Kardinalitetet kodohen me truncated insertion sorting network dhe variabla
ndihmëse OR/AND. Kjo shmang gjenerimin kombinatorial të klauzolave për
Exactly-10-of-100.

Për instancën shembull me 100 mysafirë, encoderi prodhon:

| Madhësia | Vlera |
|---|---:|
| Variabla bazë x(i,t) | 1,000 |
| Variabla totale me auxiliare | 145,240 |
| Klauzola | 433,040 |

Skedari example-witness.json jep një vendosje konkrete të vlefshme. Programi
e zgjeron atë në vlerat e të gjitha gate-ve ndihmëse dhe kontrollon çdo
klauzolë: semantic-valid = true dhe cnf-valid = true për të 145,240
literalet e modelit. Formula DIMACS mund të përdoret gjithashtu me CaDiCaL,
Kissat ose MiniSat.

## 3. Killer Sudoku si CSP

Rregullat bazë:
https://sudoku.com/killer

Modeli CSP ka 81 variabla X(r,c), secila me domainin {1,...,9}.

- AllDifferent për çdo rresht.
- AllDifferent për çdo kolonë.
- AllDifferent për çdo bllok 3 × 3.
- Për çdo cage C me target s: shuma e X(r,c) në C është s dhe vlerat në C
  janë të ndryshme.
- Givens, kur ekzistojnë, janë kufizime X(r,c) = v.

Solveri kombinon propagation të singleton domains, kufij minimalë dhe
maksimalë për shumën e cage, MRV dhe backtracking. Çdo zgjidhje kalon në një
validator të pavarur të të gjitha kufizimeve.

Puzzle expert-1 është marrë me licencë MIT nga:
https://github.com/tommy-andersen/killer-sudoku-solver/blob/main/expert-1.json

Rezultati:

| Matja | Vlera |
|---|---:|
| Generated | 570 |
| Expanded | 570 |
| Pruned | 291 |
| Backtracks | 553 |
| Max depth | 16 |
| Zgjidhje unike | Po |

Zgjidhja është:

    4 2 7 5 6 8 3 9 1
    9 1 5 3 4 2 7 6 8
    6 8 3 1 9 7 4 2 5
    1 3 2 6 8 5 9 4 7
    5 9 8 7 3 4 2 1 6
    7 6 4 2 1 9 8 5 3
    8 7 1 9 2 6 5 3 4
    3 4 9 8 5 1 6 7 2
    2 5 6 4 7 3 1 8 9

Uniciteti provohet duke ekzekutuar një kërkim të dytë me zgjidhjen e parë të
përjashtuar; kërkimi përfundon unsatisfiable.

## 4. Torso Decompositions me metaheuristika

Specifikimi dhe evaluator-i zyrtar ESA SpOC3:
https://github.com/esa/SpOC3/tree/main/Challenge%201%20Torso%20Decompositions

Një decision vector ka formën [p0, ..., p(n-1), t], ku p është permutim i të
gjitha nyjeve dhe t është threshold. Nyjet eliminohen majtas-djathtas. Para
heqjes së një nyje, të gjithë fqinjët e saj aktualë lidhen në clique.

Dy objektivat minimizohen:

1. torso width: maksimumi i elimination degree nga pozita t deri në fund;
2. threshold t, që është ekuivalent me maksimizimin e torso size n - t.

Evaluator-i zyrtar ndërpret një permutim nëse ndonjë elimination degree kalon
500. Implementimi zbaton të njëjtin cutoff dhe nuk shkruan vektorë të tillë.

### Algoritmi

- Për grafet e vogla: minimum-fill construction dhe simulated annealing me
  lëvizje swap ose remove/insert.
- Për grafet zyrtare: randomized minimum-degree GRASP construction me
  restricted candidate list.
- Mbi çdo permutim bëhet bounded first-improvement local search me swap dhe
  remove/insert.
- Një evaluation prodhon profilin për 20 thresholds pa e rindërtuar grafikun
  20 herë.
- Pikat e dominuara dhe duplikatet hiqen; ruhen jo më shumë se 20 decision
  vectors.
- Seed i eksperimenteve është 42.

### Dataset-et dhe rezultatet zyrtare

| Dataset | Problem id | Nyje | Brinjë | Pika Pareto | Whole width |
|---|---|---:|---:|---:|---:|
| easy.gr | small-graph | 1,357 | 2,280 | 2 | 20 |
| medium.gr | medium-graph | 1,399 | 13,799 | 5 | 285 |
| hard.gr | large-graph | 2,426 | 253,895 | 7 | 499 |

Pikat (threshold, torso width):

- easy: (0,20), (1356,0)
- medium: (0,285), (1177,221), (1251,147), (1324,74), (1398,0)
- hard: (0,499), (766,498), (1021,497), (2042,383), (2170,255),
  (2297,128), (2425,0)

Të tri JSON submission-et janë rilexuar dhe rivlerësuar kundrejt edge lists
zyrtare. Çdo permutim përmban saktësisht nyjet 0..n-1, threshold është në
interval dhe whole width nuk kalon 500. Metaheuristikat nuk garantojnë optimum
global; këto janë zgjidhje të vlefshme dhe të riprodhueshme, jo pretendim për
rekord të leaderboard-it.

## Riprodhimi

Nga folderi semester-assignment-2:

    python3 -m ai_assignment blocked-queens-compare data/blocked-queens/benchmark-12.txt
    python3 -m ai_assignment seating-sat data/seating/example.json out/seating.cnf
    python3 -m ai_assignment seating-verify data/seating/example.json data/seating/example-witness.json
    python3 -m ai_assignment killer-sudoku data/killer-sudoku/expert-1.json --check-unique
    python3 -m ai_assignment torso data/torso/official/easy.gr 400 results/torso/easy-submission.json small-graph 42
    python3 -m unittest discover -s tests -p 'test_*.py' -v

## Kufizimet

- A* dhe backtracking CSP mbeten eksponencialë në rastin më të keq.
- Encoderi definon dhe verifikon CNF-në; një SAT solver i jashtëm nevojitet
  vetëm nëse dëshirohet kërkim i një modeli të panjohur.
- Rezultati i local search varet nga buxheti dhe seed; nuk ka garanci optimumi.
- Dataset-et e palëve të treta kanë burimin dhe licencën të dokumentuar pranë
  skedarëve.
