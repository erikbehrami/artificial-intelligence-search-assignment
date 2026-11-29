from __future__ import annotations

import heapq
import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class Graph:
    order: int
    edges: frozenset[tuple[int, int]]

    def __post_init__(self) -> None:
        if self.order < 1:
            raise ValueError("Graph must contain at least one vertex")
        if any(not (0 <= left < right < self.order) for left, right in self.edges):
            raise ValueError("Edges must be normalized pairs of valid, distinct vertices")


@dataclass(frozen=True)
class TorsoSolution:
    permutation: tuple[int, ...]
    threshold: int
    torso_width: int
    whole_width: int

    @property
    def torso_size(self) -> int:
        return len(self.permutation) - self.threshold

    @property
    def decision_vector(self) -> tuple[int, ...]:
        return self.permutation + (self.threshold,)


def read_graph(path: Path) -> Graph:
    edges: set[tuple[int, int]] = set()
    largest = -1
    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.partition("#")[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 2:
            raise ValueError(f"Line {line_number}: expected two vertex numbers")
        left, right = map(int, parts)
        if left < 0 or right < 0 or left == right:
            raise ValueError(f"Line {line_number}: invalid edge")
        left, right = sorted((left, right))
        edges.add((left, right))
        largest = max(largest, left, right)
    if largest < 0:
        raise ValueError("Edge list is empty")
    return Graph(largest + 1, frozenset(edges))


def elimination_degrees(
    graph: Graph,
    permutation: Sequence[int],
    cutoff: int | None = None,
) -> tuple[int, ...]:
    """Official fill-in process: eliminate left-to-right and clique later neighbors."""
    if len(permutation) != graph.order or set(permutation) != set(range(graph.order)):
        raise ValueError("Permutation must contain every graph vertex exactly once")
    position = {vertex: index for index, vertex in enumerate(permutation)}
    adjacency = [set() for _ in range(graph.order)]
    for left, right in graph.edges:
        adjacency[left].add(right)
        adjacency[right].add(left)
    degrees: list[int] = []
    for index, vertex in enumerate(permutation):
        later = [neighbor for neighbor in adjacency[vertex] if position[neighbor] > index]
        degrees.append(len(later))
        if cutoff is not None and len(later) > cutoff:
            return tuple(degrees + [cutoff + 1] * (graph.order - len(degrees)))
        for offset, left in enumerate(later):
            for right in later[offset + 1 :]:
                adjacency[left].add(right)
                adjacency[right].add(left)
        for neighbor in later:
            adjacency[neighbor].discard(vertex)
        adjacency[vertex].clear()
    return tuple(degrees)


def evaluate(graph: Graph, permutation: Sequence[int], threshold: int) -> TorsoSolution:
    if not 0 <= threshold < graph.order:
        raise ValueError("Threshold must be in 0..n-1")
    normalized = tuple(permutation)
    degrees = elimination_degrees(graph, normalized)
    return TorsoSolution(normalized, threshold, max(degrees[threshold:]), max(degrees))


def greedy_min_fill(graph: Graph) -> tuple[int, ...]:
    """Exact minimum-fill construction, intended for small graphs."""
    adjacency = [set() for _ in range(graph.order)]
    for left, right in graph.edges:
        adjacency[left].add(right)
        adjacency[right].add(left)
    active = set(range(graph.order))
    result: list[int] = []
    while active:
        def score(vertex: int) -> tuple[int, int, int]:
            neighbors = adjacency[vertex] & active
            missing = sum(1 for left in neighbors for right in neighbors if left < right and right not in adjacency[left])
            return missing, len(neighbors), vertex

        vertex = min(active, key=score)
        neighbors = list(adjacency[vertex] & active)
        for offset, left in enumerate(neighbors):
            for right in neighbors[offset + 1 :]:
                adjacency[left].add(right)
                adjacency[right].add(left)
        active.remove(vertex)
        result.append(vertex)
    return tuple(result)


def greedy_min_degree(
    graph: Graph,
    seed: int = 0,
    restricted_candidates: int = 1,
) -> tuple[int, ...]:
    """Scalable randomized minimum-degree construction used by GRASP.

    A restricted_candidates value of 1 is deterministic. Larger values
    randomly choose among the best current candidates and therefore provide
    diverse starts while still preferring low fill degrees.
    """
    if restricted_candidates < 1:
        raise ValueError("restricted_candidates must be positive")
    rng = random.Random(seed)
    adjacency = [set() for _ in range(graph.order)]
    for left, right in graph.edges:
        adjacency[left].add(right)
        adjacency[right].add(left)
    active = [True] * graph.order
    heap = [(len(adjacency[vertex]), vertex) for vertex in range(graph.order)]
    heapq.heapify(heap)
    result: list[int] = []

    def valid_candidate() -> tuple[int, int] | None:
        while heap:
            degree, vertex = heapq.heappop(heap)
            if active[vertex] and degree == len(adjacency[vertex]):
                return degree, vertex
        return None

    while len(result) < graph.order:
        candidates: list[tuple[int, int]] = []
        for _ in range(restricted_candidates):
            candidate = valid_candidate()
            if candidate is None:
                break
            candidates.append(candidate)
        if not candidates:
            raise RuntimeError("No active vertex remained in the degree heap")
        chosen_index = rng.randrange(len(candidates)) if len(candidates) > 1 else 0
        _, vertex = candidates.pop(chosen_index)
        for candidate in candidates:
            heapq.heappush(heap, candidate)

        neighbors = list(adjacency[vertex])
        changed = set(neighbors)
        for offset, left in enumerate(neighbors):
            missing = set(neighbors[offset + 1 :]) - adjacency[left]
            for right in missing:
                adjacency[left].add(right)
                adjacency[right].add(left)
                changed.add(left)
                changed.add(right)
        active[vertex] = False
        for neighbor in neighbors:
            adjacency[neighbor].discard(vertex)
        adjacency[vertex].clear()
        for neighbor in changed:
            if active[neighbor]:
                heapq.heappush(heap, (len(adjacency[neighbor]), neighbor))
        result.append(vertex)
    return tuple(result)


def _thresholds(order: int, count: int = 20) -> tuple[int, ...]:
    count = min(count, order)
    return tuple(sorted({round(index * (order - 1) / max(1, count - 1)) for index in range(count)}))


def _profile(
    graph: Graph,
    permutation: Sequence[int],
    thresholds: Sequence[int],
) -> tuple[TorsoSolution, ...]:
    normalized = tuple(permutation)
    degrees = elimination_degrees(graph, normalized, cutoff=500)
    suffix_max = [0] * graph.order
    running = 0
    for index in range(graph.order - 1, -1, -1):
        running = max(running, degrees[index])
        suffix_max[index] = running
    whole_width = suffix_max[0]
    return tuple(
        TorsoSolution(normalized, threshold, suffix_max[threshold], whole_width)
        for threshold in thresholds
    )


def _profile_score(solutions: Sequence[TorsoSolution]) -> int:
    """Scalar score used only inside local search; output remains multiobjective."""
    if not solutions:
        return 0
    penalty = max(0, solutions[0].whole_width - 500) * 1_000_000
    return penalty + sum(solution.torso_width for solution in solutions)


def local_search(
    graph: Graph,
    permutation: Sequence[int],
    thresholds: Sequence[int],
    moves: int,
    seed: int,
) -> tuple[int, ...]:
    """First-improvement swap/insert search over a complete permutation."""
    rng = random.Random(seed)
    current = tuple(permutation)
    current_score = _profile_score(_profile(graph, current, thresholds))
    for _ in range(max(0, moves)):
        candidate = list(current)
        left, right = rng.sample(range(graph.order), 2)
        if rng.random() < 0.75:
            candidate[left], candidate[right] = candidate[right], candidate[left]
        else:
            candidate.insert(right, candidate.pop(left))
        candidate_tuple = tuple(candidate)
        candidate_score = _profile_score(_profile(graph, candidate_tuple, thresholds))
        if candidate_score < current_score:
            current = candidate_tuple
            current_score = candidate_score
    return current


def simulated_annealing(
    graph: Graph,
    threshold: int,
    iterations: int = 2_000,
    seed: int = 0,
    initial: Sequence[int] | None = None,
) -> TorsoSolution:
    """Swap/insert local search for one point on the size-width trade-off curve."""
    rng = random.Random(seed)
    current = tuple(initial) if initial is not None else (
        greedy_min_fill(graph) if graph.order <= 250 else greedy_min_degree(graph)
    )
    current_solution = evaluate(graph, current, threshold)
    best = current_solution

    def energy(solution: TorsoSolution) -> float:
        # Width >500 is invalid in the official task; keep a large soft penalty.
        return solution.torso_width + max(0, solution.whole_width - 500) * 1_000

    for iteration in range(max(0, iterations)):
        candidate = list(current_solution.permutation)
        left, right = rng.sample(range(graph.order), 2)
        if rng.random() < 0.75:
            candidate[left], candidate[right] = candidate[right], candidate[left]
        else:
            value = candidate.pop(left)
            candidate.insert(right, value)
        candidate_solution = evaluate(graph, candidate, threshold)
        delta = energy(candidate_solution) - energy(current_solution)
        temperature = max(0.01, 5.0 * (1.0 - iteration / max(1, iterations)))
        if delta <= 0 or rng.random() < math.exp(-delta / temperature):
            current_solution = candidate_solution
        if energy(current_solution) < energy(best):
            best = current_solution
    return best


def approximate_pareto_front(
    graph: Graph,
    thresholds: Sequence[int] | None = None,
    iterations: int = 2_000,
    seed: int = 0,
) -> tuple[TorsoSolution, ...]:
    if thresholds is None:
        thresholds = _thresholds(graph.order)
    thresholds = tuple(sorted(set(thresholds)))
    if not thresholds or any(not 0 <= threshold < graph.order for threshold in thresholds):
        raise ValueError("Every threshold must be in 0..n-1")

    # Small instances can afford threshold-specific simulated annealing. For
    # official instances, GRASP restarts plus bounded permutation local search
    # avoid thousands of full graph evaluations.
    solutions: list[TorsoSolution] = []
    if graph.order <= 250:
        budget = max(0, iterations // len(thresholds))
        initial = greedy_min_fill(graph)
        solutions.extend(
            simulated_annealing(graph, threshold, budget, seed + index, initial)
            for index, threshold in enumerate(thresholds)
        )
    else:
        restarts = 1 if graph.order > 2_000 else min(8, max(2, 1 + iterations // 400))
        moves_per_restart = min(12, max(1, iterations // max(1, restarts * 100)))
        for restart in range(restarts):
            rcl = 1 if restart == 0 else 2 + restart % 5
            permutation = greedy_min_degree(graph, seed + restart, rcl)
            permutation = local_search(
                graph,
                permutation,
                thresholds,
                moves_per_restart,
                seed + 10_000 + restart,
            )
            solutions.extend(_profile(graph, permutation, thresholds))
    # The official evaluator aborts as soon as any elimination degree exceeds
    # 500, so such permutations must not enter the submitted Pareto front.
    solutions = [solution for solution in solutions if solution.whole_width <= 500]
    unique: dict[tuple[int, int], TorsoSolution] = {}
    for solution in solutions:
        key = (solution.threshold, solution.torso_width)
        if key not in unique or solution.whole_width < unique[key].whole_width:
            unique[key] = solution
    solutions = list(unique.values())

    # Keep non-dominated points: minimize threshold and torso width.
    front = [
        solution
        for solution in solutions
        if not any(
            other.threshold <= solution.threshold
            and other.torso_width <= solution.torso_width
            and (other.threshold < solution.threshold or other.torso_width < solution.torso_width)
            for other in solutions
        )
    ]
    return tuple(sorted(front, key=lambda solution: (solution.threshold, solution.torso_width)))


def write_submission(solutions: Sequence[TorsoSolution], problem_id: str, path: Path) -> None:
    if not 1 <= len(solutions) <= 20:
        raise ValueError("An ESA submission must contain between 1 and 20 decision vectors")
    if problem_id not in {"small-graph", "medium-graph", "large-graph"}:
        raise ValueError("Unknown ESA problem id")
    payload = [
        {
            "decisionVector": [list(solution.decision_vector) for solution in solutions],
            "problem": problem_id,
            "challenge": "spoc-3-torso-decompositions",
        }
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def read_submission(
    graph: Graph,
    path: Path,
    expected_problem_id: str,
) -> tuple[TorsoSolution, ...]:
    """Parse and independently evaluate an ESA submission JSON file."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list) or len(payload) != 1:
        raise ValueError("Submission must be a one-item JSON list")
    item = payload[0]
    if item.get("challenge") != "spoc-3-torso-decompositions":
        raise ValueError("Wrong challenge id")
    if item.get("problem") != expected_problem_id:
        raise ValueError("Wrong problem id")
    vectors = item.get("decisionVector")
    if not isinstance(vectors, list) or not 1 <= len(vectors) <= 20:
        raise ValueError("Submission must contain between 1 and 20 decision vectors")
    solutions: list[TorsoSolution] = []
    degree_cache: dict[tuple[int, ...], tuple[int, ...]] = {}
    for vector in vectors:
        if not isinstance(vector, list) or len(vector) != graph.order + 1:
            raise ValueError("A decision vector must contain n permutation entries and one threshold")
        permutation = tuple(int(vertex) for vertex in vector[:-1])
        threshold = int(vector[-1])
        if not 0 <= threshold < graph.order:
            raise ValueError("Threshold is outside 0..n-1")
        if permutation not in degree_cache:
            degree_cache[permutation] = elimination_degrees(graph, permutation)
        degrees = degree_cache[permutation]
        solution = TorsoSolution(permutation, threshold, max(degrees[threshold:]), max(degrees))
        if solution.whole_width > 500:
            raise ValueError("Decision vector exceeds the official whole-width cutoff of 500")
        solutions.append(solution)
    return tuple(solutions)
