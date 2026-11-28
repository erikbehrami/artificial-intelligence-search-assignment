from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from ai_assignment.common import SearchStats, SolverResult

Cell = tuple[int, int]
Board = tuple[int, ...]
DIGITS = frozenset(range(1, 10))


@dataclass(frozen=True)
class Cage:
    target: int
    cells: tuple[Cell, ...]


@dataclass(frozen=True)
class KillerSudoku:
    cages: tuple[Cage, ...]
    givens: Board = (0,) * 81

    def __post_init__(self) -> None:
        if len(self.givens) != 81 or any(value not in range(10) for value in self.givens):
            raise ValueError("givens must contain 81 values from 0 to 9")
        all_cells = [cell for cage in self.cages for cell in cage.cells]
        expected = {(row, col) for row in range(9) for col in range(9)}
        if set(all_cells) != expected or len(all_cells) != 81:
            raise ValueError("Cages must partition all 81 cells exactly once")
        for cage in self.cages:
            if not cage.cells or cage.target < 1:
                raise ValueError("Every cage needs cells and a positive sum")
            if len(cage.cells) > 9:
                raise ValueError("A cage cannot contain more than nine unique digits")


def read(path: Path) -> KillerSudoku:
    data = json.loads(path.read_text(encoding="utf-8"))
    cages = tuple(
        Cage(
            int(item["sum"]),
            tuple((int(row) - 1, int(col) - 1) for row, col in item["cells"]),
        )
        for item in data["cages"]
    )
    raw_givens = data.get("givens", [0] * 81)
    if len(raw_givens) == 9 and all(isinstance(row, list) for row in raw_givens):
        raw_givens = [value for row in raw_givens for value in row]
    return KillerSudoku(cages, tuple(int(value) for value in raw_givens))


def _index(cell: Cell) -> int:
    return cell[0] * 9 + cell[1]


def _build_cage_map(problem: KillerSudoku) -> dict[Cell, Cage]:
    return {cell: cage for cage in problem.cages for cell in cage.cells}


def _unit_values(board: Sequence[int], row: int, col: int) -> set[int]:
    values = {board[row * 9 + other] for other in range(9)}
    values.update(board[other * 9 + col] for other in range(9))
    box_row, box_col = row // 3 * 3, col // 3 * 3
    values.update(board[r * 9 + c] for r in range(box_row, box_row + 3) for c in range(box_col, box_col + 3))
    values.discard(0)
    return values


def _cage_allows(board: Sequence[int], cage: Cage, cell: Cell, value: int) -> bool:
    existing = [board[_index(other)] for other in cage.cells if other != cell and board[_index(other)] != 0]
    if value in existing:
        return False
    subtotal = sum(existing) + value
    remaining = len(cage.cells) - len(existing) - 1
    if remaining == 0:
        return subtotal == cage.target
    available = sorted(DIGITS - set(existing) - {value})
    if len(available) < remaining:
        return False
    return subtotal + sum(available[:remaining]) <= cage.target <= subtotal + sum(available[-remaining:])


def candidates(board: Sequence[int], problem: KillerSudoku, cell: Cell, cage_map: dict[Cell, Cage] | None = None) -> frozenset[int]:
    row, col = cell
    if board[_index(cell)]:
        return frozenset({board[_index(cell)]})
    cage = (cage_map or _build_cage_map(problem))[cell]
    forbidden = _unit_values(board, row, col)
    return frozenset(value for value in DIGITS - forbidden if _cage_allows(board, cage, cell, value))


def solve(
    problem: KillerSudoku,
    node_limit: int = 2_000_000,
    excluded_solutions: Sequence[Board] = (),
) -> SolverResult[Board]:
    """CSP solver with propagation, MRV, cage bounds and backtracking."""
    stats = SearchStats()
    stats.start()
    cage_map = _build_cage_map(problem)
    initial = list(problem.givens)
    limit_reached = False
    excluded = {tuple(solution) for solution in excluded_solutions}

    def propagate(board: list[int]) -> tuple[bool, list[int]]:
        while True:
            changed = False
            for position, current in enumerate(board):
                if current:
                    continue
                cell = divmod(position, 9)
                domain = candidates(board, problem, cell, cage_map)
                if not domain:
                    return False, board
                if len(domain) == 1:
                    board[position] = next(iter(domain))
                    changed = True
            if not changed:
                return True, board

    def search(board: list[int], depth: int) -> Board | None:
        nonlocal limit_reached
        if stats.expanded >= node_limit:
            limit_reached = True
            return None
        stats.expanded += 1
        stats.observe_depth(depth)
        consistent, board = propagate(board)
        if not consistent:
            stats.pruned += 1
            return None
        if all(board):
            solution = tuple(board)
            if is_valid(solution, problem) and solution not in excluded:
                return solution
            stats.pruned += 1
            return None
        domains = [
            (len(domain := candidates(board, problem, divmod(position, 9), cage_map)), position, domain)
            for position, value in enumerate(board)
            if value == 0
        ]
        _, position, domain = min(domains, key=lambda item: item[0])
        for value in sorted(domain):
            child = board.copy()
            child[position] = value
            stats.generated += 1
            result = search(child, depth + 1)
            if result is not None:
                return result
            if limit_reached:
                return None
            stats.backtracks += 1
        return None

    # Reject contradictory givens before searching.
    for position, value in enumerate(initial):
        if value:
            copy = initial.copy()
            copy[position] = 0
            if value not in candidates(copy, problem, divmod(position, 9), cage_map):
                stats.finish()
                return SolverResult(None, False, "invalid givens", stats)
    stats.generated = 1
    solution = search(initial, 0)
    stats.finish()
    if solution is not None:
        return SolverResult(solution, True, "solved", stats)
    status = f"node limit exceeded ({node_limit})" if limit_reached else "unsatisfiable"
    return SolverResult(None, False, status, stats)


def has_unique_solution(problem: KillerSudoku, node_limit: int = 2_000_000) -> bool:
    """Prove uniqueness by searching for a second solution."""
    first = solve(problem, node_limit)
    if first.solution is None:
        return False
    second = solve(problem, node_limit, (first.solution,))
    return second.solution is None and second.status == "unsatisfiable"


def is_valid(board: Sequence[int], problem: KillerSudoku) -> bool:
    if len(board) != 81 or any(value not in DIGITS for value in board):
        return False
    required = set(DIGITS)
    if any(set(board[row * 9 : row * 9 + 9]) != required for row in range(9)):
        return False
    if any({board[row * 9 + col] for row in range(9)} != required for col in range(9)):
        return False
    for box_row in range(0, 9, 3):
        for box_col in range(0, 9, 3):
            if {board[row * 9 + col] for row in range(box_row, box_row + 3) for col in range(box_col, box_col + 3)} != required:
                return False
    for cage in problem.cages:
        values = [board[_index(cell)] for cell in cage.cells]
        if sum(values) != cage.target or len(values) != len(set(values)):
            return False
    return all(not given or board[position] == given for position, given in enumerate(problem.givens))


def format_board(board: Sequence[int]) -> str:
    return "\n".join(" ".join(str(value) for value in board[row * 9 : row * 9 + 9]) for row in range(9))
