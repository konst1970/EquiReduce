"""A hidden coordinate: two exponential equations that depend on x - y.

    x + y + exp(x - y) = 0
    2x + 2y + exp((x - y)^2) - 3 = 0

Neither equation is affine in x or y, but both are affine along (1, 1).
The coordinate search finds u = x - y without being told and reduces the
system to one equation, exp(u^2) - 2 exp(u) - 3 = 0, with
x = (u - exp(u)) / 2 and y = -(u + exp(u)) / 2.
"""

import sympy as sp

from equireduce import ReductionOptions, System, search_coordinates


def make_system():
    x, y = sp.symbols("x y", real=True)
    system = System.algebraic(
        (x + y + sp.exp(x - y), 2 * x + 2 * y + sp.exp((x - y) ** 2) - 3),
        (x, y),
    )
    return system, ReductionOptions(max_candidates=32, coefficient_bound=2)


if __name__ == "__main__":
    system, options = make_system()
    result = search_coordinates(system, options=options)
    print(result.remaining_unknowns)
    print(result.reduced_system.residuals)
    print(dict(result.reconstruction))
    status = result.symbolic_check.status.value
    print(f"coverage: {result.coverage}; certificate: {status}")
