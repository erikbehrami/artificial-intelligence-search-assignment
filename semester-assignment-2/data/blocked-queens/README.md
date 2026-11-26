# Blocked N-Queens datasets

"example-4.txt" follows the official ASP Competition syntax. The benchmark
instances for N=8, 10 and 12 were generated deterministically for this
assignment. Blocked cells are selected by
"(7*row + 3*column + N) mod 11 < 2", excluding one known valid solution,
so every benchmark is guaranteed to be satisfiable.

Problem specification:
https://dtai.cs.kuleuven.be/events/ASP-competition/Benchmarks/BlockedQueens.shtml
