from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence


@dataclass
class CNF:
    variable_count: int = 0
    clauses: list[tuple[int, ...]] = field(default_factory=list)
    gate_definitions: list[tuple[int, str, int, int]] = field(default_factory=list)

    def new_variable(self) -> int:
        self.variable_count += 1
        return self.variable_count

    def add(self, *literals: int) -> None:
        if not literals or any(literal == 0 for literal in literals):
            raise ValueError("A CNF clause must contain non-zero literals")
        self.clauses.append(tuple(literals))

    def _or(self, left: int, right: int) -> int:
        result = self.new_variable()
        self.gate_definitions.append((result, "or", left, right))
        self.add(-left, result)
        self.add(-right, result)
        self.add(left, right, -result)
        return result

    def _and(self, left: int, right: int) -> int:
        result = self.new_variable()
        self.gate_definitions.append((result, "and", left, right))
        self.add(left, -result)
        self.add(right, -result)
        self.add(-left, -right, result)
        return result

    def at_most(self, literals: Sequence[int], bound: int) -> None:
        """Cardinality encoding using a truncated insertion sorting network."""
        if bound < 0:
            contradiction = self.new_variable()
            self.add(contradiction)
            self.add(-contradiction)
            return
        if len(literals) <= bound:
            return
        if bound == 0:
            for literal in literals:
                self.add(-literal)
            return
        sorted_prefix: list[int] = []
        for literal in literals:
            carry = literal
            next_prefix: list[int] = []
            for old in sorted_prefix:
                next_prefix.append(self._or(carry, old))
                carry = self._and(carry, old)
            next_prefix.append(carry)
            sorted_prefix = next_prefix[: bound + 1]
        self.add(-sorted_prefix[bound])

    def exactly(self, literals: Sequence[int], count: int) -> None:
        if not 0 <= count <= len(literals):
            raise ValueError("Invalid exact-cardinality bound")
        self.at_most(literals, count)
        self.at_most([-literal for literal in literals], len(literals) - count)

    def to_dimacs(self, comments: Iterable[str] = ()) -> str:
        lines = [*(f"c {comment}" for comment in comments), f"p cnf {self.variable_count} {len(self.clauses)}"]
        lines.extend(" ".join(map(str, clause)) + " 0" for clause in self.clauses)
        return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class SeatingInstance:
    genders: tuple[str, ...]
    incompatible: tuple[tuple[int, int], ...] = ()
    together: tuple[tuple[int, int], ...] = ()
    tables: int = 10
    seats_per_table: int = 10

    def __post_init__(self) -> None:
        if len(self.genders) != self.tables * self.seats_per_table:
            raise ValueError("The guest count must equal tables × seats_per_table")
        if any(gender.upper() not in {"M", "F"} for gender in self.genders):
            raise ValueError("Every gender must be M or F")
        for pair in self.incompatible + self.together:
            if len(pair) != 2 or pair[0] == pair[1] or any(not 0 <= guest < len(self.genders) for guest in pair):
                raise ValueError(f"Invalid guest pair: {pair}")


@dataclass(frozen=True)
class SeatingEncoding:
    cnf: CNF
    assignment_variables: tuple[tuple[int, ...], ...]


def read(path: Path) -> SeatingInstance:
    data = json.loads(path.read_text(encoding="utf-8"))
    genders = data["genders"]
    if isinstance(genders, str):
        genders = list(genders.replace(" ", "").replace(",", ""))

    def pairs(name: str) -> tuple[tuple[int, int], ...]:
        return tuple((int(left) - 1, int(right) - 1) for left, right in data.get(name, []))

    return SeatingInstance(
        tuple(str(gender).upper() for gender in genders),
        pairs("incompatible"),
        pairs("together"),
        int(data.get("tables", 10)),
        int(data.get("seats_per_table", 10)),
    )


def encode(instance: SeatingInstance) -> SeatingEncoding:
    cnf = CNF()
    guests = len(instance.genders)
    assignment = tuple(tuple(cnf.new_variable() for _ in range(instance.tables)) for _ in range(guests))

    # Every guest sits at exactly one table.
    for guest in range(guests):
        cnf.exactly(assignment[guest], 1)

    # Every table contains exactly the declared number of guests.
    for table in range(instance.tables):
        cnf.exactly([assignment[guest][table] for guest in range(guests)], instance.seats_per_table)

    for left, right in instance.incompatible:
        for table in range(instance.tables):
            cnf.add(-assignment[left][table], -assignment[right][table])

    for left, right in instance.together:
        for table in range(instance.tables):
            cnf.add(-assignment[left][table], assignment[right][table])
            cnf.add(-assignment[right][table], assignment[left][table])

    # With ten seats and binary gender, |M-F| <= 3 is equivalent to 4..6 of each gender.
    male = [guest for guest, gender in enumerate(instance.genders) if gender.upper() == "M"]
    female = [guest for guest, gender in enumerate(instance.genders) if gender.upper() == "F"]
    for table in range(instance.tables):
        cnf.at_most([assignment[guest][table] for guest in male], 6)
        cnf.at_most([assignment[guest][table] for guest in female], 6)

    return SeatingEncoding(cnf, assignment)


def write_dimacs(encoding: SeatingEncoding, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        encoding.cnf.to_dimacs(
            [
                "x(g,t) means guest g+1 is assigned to table t+1",
                "auxiliary variables implement exact/at-most cardinalities",
            ]
        ),
        encoding="utf-8",
    )


def decode_model(model: Iterable[int], encoding: SeatingEncoding) -> tuple[int, ...]:
    true_variables = {literal for literal in model if literal > 0}
    result: list[int] = []
    for variables in encoding.assignment_variables:
        tables = [table for table, variable in enumerate(variables) if variable in true_variables]
        if len(tables) != 1:
            raise ValueError("Model does not assign every guest to exactly one table")
        result.append(tables[0])
    return tuple(result)


def is_valid_assignment(tables: Sequence[int], instance: SeatingInstance) -> bool:
    if len(tables) != len(instance.genders) or any(not 0 <= table < instance.tables for table in tables):
        return False
    if any(tables.count(table) != instance.seats_per_table for table in range(instance.tables)):
        return False
    if any(tables[left] == tables[right] for left, right in instance.incompatible):
        return False
    if any(tables[left] != tables[right] for left, right in instance.together):
        return False
    for table in range(instance.tables):
        male = sum(tables[guest] == table and gender.upper() == "M" for guest, gender in enumerate(instance.genders))
        female = instance.seats_per_table - male
        if abs(male - female) > 3:
            return False
    return True


def read_witness(path: Path) -> tuple[int, ...]:
    """Read a one-based table number for every guest."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return tuple(int(table) - 1 for table in data["tables"])


def model_from_assignment(
    tables: Sequence[int],
    encoding: SeatingEncoding,
) -> tuple[int, ...]:
    """Extend a seating witness to all deterministic sorting-network gates."""
    if len(tables) != len(encoding.assignment_variables):
        raise ValueError("Witness must assign every guest")
    values: dict[int, bool] = {}
    for guest, variables in enumerate(encoding.assignment_variables):
        if not 0 <= tables[guest] < len(variables):
            raise ValueError("Witness contains an invalid table")
        for table, variable in enumerate(variables):
            values[variable] = table == tables[guest]

    def literal_value(literal: int) -> bool:
        value = values.get(abs(literal))
        if value is None:
            raise ValueError(f"Variable {abs(literal)} is not defined")
        return value if literal > 0 else not value

    for result, operation, left, right in encoding.cnf.gate_definitions:
        if operation == "or":
            values[result] = literal_value(left) or literal_value(right)
        elif operation == "and":
            values[result] = literal_value(left) and literal_value(right)
        else:
            raise ValueError(f"Unknown gate operation: {operation}")
    if len(values) != encoding.cnf.variable_count:
        raise ValueError("CNF contains variables without a witness definition")
    return tuple(
        variable if values[variable] else -variable
        for variable in range(1, encoding.cnf.variable_count + 1)
    )


def is_cnf_model(cnf: CNF, model: Iterable[int]) -> bool:
    """Check a complete or partial signed-literal model against every clause."""
    literals = set(model)
    if any(-literal in literals for literal in literals):
        return False
    return all(any(literal in literals for literal in clause) for clause in cnf.clauses)
