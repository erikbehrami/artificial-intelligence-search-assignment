from __future__ import annotations

import heapq
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

from ai_assignment.common import SearchStats, SolverResult

State = tuple[int, ...]
Heuristic = Callable[[State, "BlockedQueens"], float]


@dataclass(frozen=True)
class BlockedQueens:
    size: int
    blocked: frozenset[tuple[int, int]]

    def __post_init__(self) -> None:
        if self.size < 1:
            raise ValueError("Board size must be positive")
        if any(not (0 <= row < self.size and 0 <= col < self.size) for row, col in self.blocked):
            raise ValueError("A blocked square is outside the board")


def read(path: Path) -> BlockedQueens:
    """Read the official ASP-competition num(...)/block(... ) format."""
    text = path.read_text(encoding="utf-8")
    numbers = [int(value) for value in re.findall(r"\bnum\s*\(\s*(\d+)\s*\)\s*\.", text)]
    if not numbers:
        raise ValueError("Input must contain at least one num(i). fact")
    expected = list(range(1, max(numbers) + 1))
    if sorted(set(numbers)) != expected:
        raise ValueError("num facts must define consecutive indices 1..N")
    blocked = frozenset(
        (int(row) - 1, int(col) - 1)
        for row, col in re.findall(r"\bblock\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)\s*\.", text)
    )
    return BlockedQueens(max(numbers), blocked)


def legal_columns(state: State, problem: BlockedQueens, row: int | None = None) -> tuple[int, ...]:
    row = len(state) if row is None else row
    used_columns = set(state)
    return tuple(
        col
        for col in range(problem.size)
        if (row, col) not in problem.blocked
        and col not in used_columns
        and all(abs(row - previous_row) != abs(col - previous_col) for previous_row, previous_col in enumerate(state))
    )


def h_zero(state: State, problem: BlockedQueens) -> float:
    """Uniform-cost search baseline; admissible but uninformed."""
    return 0.0


def h_remaining(state: State, problem: BlockedQueens) -> float:
    """Exact number of placement actions still required; admissible and consistent."""
    return float(problem.size - len(state))


def h_constrained_rows(state: State, problem: BlockedQueens) -> float:
    """Non-admissible pressure estimate based on future-row mobility."""
    remaining = problem.size - len(state)
    if remaining == 0:
        return 0.0
    pressure = 0.0
    for row in range(len(state), problem.size):
        options = len(legal_columns(state, problem, row))
        if options == 0:
            return math.inf
        pressure += (problem.size - options) / problem.size
    return remaining + pressure


def h_blocked_density(state: State, problem: BlockedQueens) -> float:
    """Non-admissible estimate using only blocked cells in unassigned rows."""
    remaining = problem.size - len(state)
    blocked = sum(row >= len(state) for row, _ in problem.blocked)
    return remaining + blocked / max(1, problem.size)


HEURISTICS: dict[str, Heuristic] = {
    "zero": h_zero,
    "remaining": h_remaining,
    "constrained": h_constrained_rows,
    "blocked-density": h_blocked_density,
}


def solve(
    problem: BlockedQueens,
    heuristic: str | Heuristic = "remaining",
    node_limit: int = 1_000_000,
) -> SolverResult[State]:
    """Solve Blocked N-Queens with A* and sound forward dead-end pruning."""
    estimate = HEURISTICS[heuristic] if isinstance(heuristic, str) else heuristic
    stats = SearchStats()
    stats.start()
    start: State = ()
    counter = 0
    frontier: list[tuple[float, int, int, State]] = [(estimate(start, problem), 0, counter, start)]
    best_cost: dict[State, int] = {start: 0}
    stats.generated = 1

    while frontier:
        stats.observe_frontier(len(frontier))
        _, negative_depth, _, state = heapq.heappop(frontier)
        cost = -negative_depth
        if best_cost.get(state) != cost:
            continue
        stats.expanded += 1
        stats.observe_depth(cost)
        if stats.expanded > node_limit:
            stats.finish()
            return SolverResult(None, False, f"node limit exceeded ({node_limit})", stats)
        if len(state) == problem.size:
            stats.finish()
            return SolverResult(state, True, "solved", stats)

        for col in legal_columns(state, problem):
            child = state + (col,)
            child_cost = cost + 1
            # If a future row already has no legal square, adding queens can never repair it.
            if any(not legal_columns(child, problem, row) for row in range(len(child), problem.size)):
                stats.pruned += 1
                continue
            if child_cost >= best_cost.get(child, math.inf):
                continue
            value = estimate(child, problem)
            if math.isinf(value):
                stats.pruned += 1
                continue
            best_cost[child] = child_cost
            counter += 1
            heapq.heappush(frontier, (child_cost + value, -child_cost, counter, child))
            stats.generated += 1

    stats.finish()
    return SolverResult(None, False, "unsatisfiable", stats)


def is_valid(solution: Sequence[int], problem: BlockedQueens) -> bool:
    if len(solution) != problem.size or len(set(solution)) != problem.size:
        return False
    for row, col in enumerate(solution):
        if not 0 <= col < problem.size or (row, col) in problem.blocked:
            return False
        for other_row in range(row):
            if abs(row - other_row) == abs(col - solution[other_row]):
                return False
    return True


def format_solution(solution: Sequence[int]) -> str:
    return "\n".join(f"queen({row + 1},{col + 1})." for row, col in enumerate(solution))


def format_board(solution: Sequence[int], problem: BlockedQueens) -> str:
    lines: list[str] = []
    for row in range(problem.size):
        lines.append(" ".join("Q" if solution[row] == col else "#" if (row, col) in problem.blocked else "." for col in range(problem.size)))
    return "\n".join(lines)
