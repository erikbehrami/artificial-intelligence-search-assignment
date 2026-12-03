# Detyra 2: AI Search, SAT, CSP dhe Metaheuristics

Implementimi i plotë i detyrës së dytë semestrale. Raporti me modelimin,
provat dhe rezultatet gjendet te
[docs/semester-assignment-2.md](docs/semester-assignment-2.md).

## Çfarë përmban

- Blocked N-Queens me A*, katër heuristika dhe benchmark-e N=8, 10, 12.
- Encoder SAT/DIMACS për 100 mysafirë, 10 tavolina, çiftet incompatible,
  çiftet together dhe balancën gjinore.
- Seating witness që verifikon semantikën dhe të gjitha 433,040 klauzolat.
- Killer Sudoku CSP me propagation, cage bounds, MRV, backtracking dhe provë
  uniciteti mbi një puzzle expert të licencuar MIT.
- Torso Decompositions me minimum-fill, GRASP/minimum-degree, simulated
  annealing, local search, Pareto filtering dhe tri dataset-et zyrtare ESA.
- JSON submission-e të validuara për small-graph, medium-graph dhe large-graph.

## Struktura

- ai_assignment/: implementimi Python.
- data/: instancat, burimet dhe licencat.
- docs/: raporti përfundimtar në shqip.
- results/torso/: tri submission-et zyrtare të gjeneruara.
- tests/: testet automatike.

## Ekzekutimi

Nga ky folder:

    python3 -m ai_assignment --help
    python3 -m ai_assignment blocked-queens-compare data/blocked-queens/benchmark-12.txt
    python3 -m ai_assignment seating-sat data/seating/example.json out/seating.cnf
    python3 -m ai_assignment seating-verify data/seating/example.json data/seating/example-witness.json
    python3 -m ai_assignment killer-sudoku data/killer-sudoku/expert-1.json --check-unique
    python3 -m ai_assignment torso data/torso/official/easy.gr 400 results/torso/easy-submission.json small-graph 42

Për dataset-et Torso përdoren id-të:

- easy.gr → small-graph
- medium.gr → medium-graph
- hard.gr → large-graph

## Testet

    python3 -m unittest discover -s tests -p 'test_*.py' -v

Kërkohet Python 3.10 ose më i ri. Nuk ka dependencies të jashtme. CNF-ja e
gjeneruar mund t'i jepet gjithashtu një solver-i si CaDiCaL, Kissat ose
MiniSat.
