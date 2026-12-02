from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from ai_assignment import blocked_queens, killer_sudoku, seating_sat, torso


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI Search, CSP, SAT and Metaheuristics Assignment")
    commands = parser.add_subparsers(dest="command", required=True)

    queens = commands.add_parser("blocked-queens", help="solve Blocked N-Queens with A*")
    queens.add_argument("file", type=Path)
    queens.add_argument("heuristic", choices=tuple(blocked_queens.HEURISTICS), nargs="?", default="remaining")
    queens.add_argument("node_limit", type=int, nargs="?", default=1_000_000)

    compare = commands.add_parser("blocked-queens-compare", help="compare all A* heuristics")
    compare.add_argument("file", type=Path)
    compare.add_argument("node_limit", type=int, nargs="?", default=1_000_000)

    seating = commands.add_parser("seating-sat", help="encode guest seating as DIMACS CNF")
    seating.add_argument("file", type=Path)
    seating.add_argument("output", type=Path, nargs="?", default=Path("out/seating.cnf"))

    seating_verify = commands.add_parser("seating-verify", help="verify a seating witness against semantics and CNF")
    seating_verify.add_argument("file", type=Path)
    seating_verify.add_argument("witness", type=Path)

    killer = commands.add_parser("killer-sudoku", help="solve Killer Sudoku as a CSP")
    killer.add_argument("file", type=Path)
    killer.add_argument("node_limit", type=int, nargs="?", default=2_000_000)
    killer.add_argument("--check-unique", action="store_true")

    torso_parser = commands.add_parser("torso", help="approximate a Torso Decompositions Pareto front")
    torso_parser.add_argument("file", type=Path)
    torso_parser.add_argument("iterations", type=int, nargs="?", default=2_000)
    torso_parser.add_argument("output", type=Path, nargs="?", default=Path("out/torso-submission.json"))
    torso_parser.add_argument("problem_id", nargs="?", default="small-graph")
    torso_parser.add_argument("seed", type=int, nargs="?", default=0)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "blocked-queens":
            _run_blocked_queens(args.file, args.heuristic, args.node_limit)
        elif args.command == "blocked-queens-compare":
            _compare_blocked_queens(args.file, args.node_limit)
        elif args.command == "seating-sat":
            _run_seating_sat(args.file, args.output)
        elif args.command == "seating-verify":
            _verify_seating(args.file, args.witness)
        elif args.command == "killer-sudoku":
            _run_killer_sudoku(args.file, args.node_limit, args.check_unique)
        elif args.command == "torso":
            _run_torso(args.file, args.iterations, args.output, args.problem_id, args.seed)
        return 0
    except (OSError, ValueError) as error:
        print(f"Error: {error}")
        return 1


def _run_blocked_queens(path: Path, heuristic: str, node_limit: int) -> None:
    problem = blocked_queens.read(path)
    result = blocked_queens.solve(problem, heuristic, node_limit)
    print(result.status)
    if result.solution is not None:
        print(blocked_queens.format_board(result.solution, problem))
        print(blocked_queens.format_solution(result.solution))
        print(f"valid={str(blocked_queens.is_valid(result.solution, problem)).lower()}")
    print(f"heuristic={heuristic}, {result.stats}")


def _compare_blocked_queens(path: Path, node_limit: int) -> None:
    problem = blocked_queens.read(path)
    for name in blocked_queens.HEURISTICS:
        result = blocked_queens.solve(problem, name, node_limit)
        print(f"{name}: status={result.status}, {result.stats}")


def _run_seating_sat(path: Path, output: Path) -> None:
    encoding = seating_sat.encode(seating_sat.read(path))
    seating_sat.write_dimacs(encoding, output)
    print(f"variables={encoding.cnf.variable_count}")
    print(f"clauses={len(encoding.cnf.clauses)}")
    print(f"output={output.resolve()}")



def _verify_seating(path: Path, witness_path: Path) -> None:
    instance = seating_sat.read(path)
    tables = seating_sat.read_witness(witness_path)
    encoding = seating_sat.encode(instance)
    semantic_valid = seating_sat.is_valid_assignment(tables, instance)
    model = seating_sat.model_from_assignment(tables, encoding)
    cnf_valid = seating_sat.is_cnf_model(encoding.cnf, model)
    print(f"semantic-valid={str(semantic_valid).lower()}")
    print(f"cnf-valid={str(cnf_valid).lower()}")
    print(f"model-literals={len(model)}")


def _run_killer_sudoku(path: Path, node_limit: int, check_unique: bool = False) -> None:
    problem = killer_sudoku.read(path)
    result = killer_sudoku.solve(problem, node_limit)
    print(result.status)
    if result.solution is not None:
        print(killer_sudoku.format_board(result.solution))
        print(f"valid={str(killer_sudoku.is_valid(result.solution, problem)).lower()}")
    print(result.stats)
    if check_unique and result.solution is not None:
        print(f"unique={str(killer_sudoku.has_unique_solution(problem, node_limit)).lower()}")


def _run_torso(path: Path, iterations: int, output: Path, problem_id: str, seed: int) -> None:
    graph = torso.read_graph(path)
    front = torso.approximate_pareto_front(graph, iterations=iterations, seed=seed)
    torso.write_submission(front, problem_id, output)
    for solution in front:
        print(
            f"threshold={solution.threshold}, size={solution.torso_size}, "
            f"torsoWidth={solution.torso_width}, wholeWidth={solution.whole_width}"
        )
    print(f"solutions={len(front)}")
    print(f"output={output.resolve()}")
