from __future__ import annotations

import unittest
from pathlib import Path

from ai_assignment import blocked_queens, killer_sudoku, seating_sat, torso

PROJECT = Path(__file__).resolve().parents[1]


class AssignmentTwoTests(unittest.TestCase):
    def test_blocked_queens_astar(self) -> None:
        problem = blocked_queens.BlockedQueens(4, frozenset({(0, 0), (1, 1), (3, 2)}))
        for heuristic in blocked_queens.HEURISTICS:
            result = blocked_queens.solve(problem, heuristic)
            self.assertTrue(result.solved)
            self.assertTrue(blocked_queens.is_valid(result.solution, problem))

    def test_blocked_queens_benchmark(self) -> None:
        problem = blocked_queens.read(PROJECT / "data/blocked-queens/benchmark-8.txt")
        for heuristic in blocked_queens.HEURISTICS:
            result = blocked_queens.solve(problem, heuristic)
            self.assertTrue(result.solved)
            self.assertTrue(blocked_queens.is_valid(result.solution, problem))

    def test_killer_sudoku_csp(self) -> None:
        problem = killer_sudoku.read(PROJECT / "data/killer-sudoku/expert-1.json")
        result = killer_sudoku.solve(problem)
        self.assertTrue(result.solved)
        self.assertTrue(killer_sudoku.is_valid(result.solution, problem))
        self.assertTrue(killer_sudoku.has_unique_solution(problem))

    def test_seating_sat_encoding_and_semantics(self) -> None:
        instance = seating_sat.SeatingInstance(
            ("M", "F", "M", "F"), incompatible=((0, 2),), together=((0, 1),), tables=2, seats_per_table=2
        )
        encoding = seating_sat.encode(instance)
        self.assertGreater(encoding.cnf.variable_count, 8)
        self.assertTrue(encoding.cnf.clauses)
        self.assertTrue(seating_sat.is_valid_assignment((0, 0, 1, 1), instance))
        self.assertFalse(seating_sat.is_valid_assignment((0, 1, 0, 1), instance))

    def test_full_seating_witness_satisfies_generated_cnf(self) -> None:
        instance = seating_sat.read(PROJECT / "data/seating/example.json")
        tables = seating_sat.read_witness(PROJECT / "data/seating/example-witness.json")
        encoding = seating_sat.encode(instance)
        model = seating_sat.model_from_assignment(tables, encoding)
        self.assertTrue(seating_sat.is_valid_assignment(tables, instance))
        self.assertTrue(seating_sat.is_cnf_model(encoding.cnf, model))
        self.assertEqual(len(model), encoding.cnf.variable_count)

    def test_torso_official_example(self) -> None:
        graph = torso.read_graph(PROJECT / "data/torso/example.txt")
        solution = torso.evaluate(graph, (0, 1, 2, 4, 5, 3, 6, 8, 9, 7), 6)
        self.assertEqual(solution.torso_size, 4)
        self.assertEqual(solution.torso_width, 2)
        front = torso.approximate_pareto_front(graph, iterations=20, seed=1)
        self.assertTrue(front)
        self.assertLessEqual(len(front), 20)
        self.assertTrue(all(item.whole_width <= 500 for item in front))
        self.assertEqual(len({(item.threshold, item.torso_width) for item in front}), len(front))

    def test_torso_official_easy_dataset(self) -> None:
        graph = torso.read_graph(PROJECT / "data/torso/official/easy.gr")
        self.assertEqual(graph.order, 1357)
        self.assertEqual(len(graph.edges), 2280)
        permutation = torso.greedy_min_degree(graph)
        solution = torso.evaluate(graph, permutation, graph.order // 2)
        self.assertLessEqual(solution.whole_width, 500)
        submitted = torso.read_submission(
            graph,
            PROJECT / "results/torso/easy-submission.json",
            "small-graph",
        )
        self.assertEqual([(item.threshold, item.torso_width) for item in submitted], [(0, 20), (1356, 0)])


if __name__ == "__main__":
    unittest.main()
