# Rezultatet e validuara

Ky folder përmban decision vectors të gatshëm për evaluator-in ESA:

| Skedari | Problem id | Vektorë | Whole width |
|---|---|---:|---:|
| torso/easy-submission.json | small-graph | 2 | 20 |
| torso/medium-submission.json | medium-graph | 5 | 285 |
| torso/hard-submission.json | large-graph | 7 | 499 |

Të tre skedarët janë rilexuar me ai_assignment.torso.read_submission dhe janë
rivlerësuar mbi edge lists zyrtare. Për secilin vektor u kontrolluan
permutimi, threshold, torso width dhe kufiri whole-width ≤ 500.

Rezultatet e A*, SAT dhe Killer Sudoku, bashkë me komandat e riprodhimit,
gjenden te docs/semester-assignment-2.md.
