from __future__ import annotations


def budget_indexes(count: int, budget: int | None) -> range | tuple[int, ...]:
    """Keep samples across the complete seeded shape, rather than cutting its tail."""
    if budget is None or budget >= count:
        return range(count)
    if budget <= 0:
        return ()
    return tuple(index * count // budget for index in range(budget))


def allocate_particle_budgets(counts: tuple[int, ...], available: int) -> tuple[int, ...]:
    """Proportional, deterministic allocation to all children due this frame."""
    total = sum(counts)
    if total <= available:
        return counts
    if total == 0 or available <= 0:
        return (0,) * len(counts)
    budgets = [count * available // total for count in counts]
    order = sorted(range(len(counts)), key=lambda i: -(counts[i] * available % total))
    for index in order[:available - sum(budgets)]:
        budgets[index] += 1
    return tuple(budgets)
