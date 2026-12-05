"""Stage S4 without Lean: tactic choices, probe selection, coefficient hints."""

import sympy as sp

from equireduce.cspr import (
    Choice,
    LeanInv,
    SymRelation,
    choice_sites,
    linear_combination_hint,
    parse_selections,
    render_lines,
    resolve_selection,
)

x, y, z, w, a, q = sp.symbols("x y z w a q", real=True)

LINES = (
    ("  have e0 : x = 1 := by ", Choice(("linear_combination h", "linarith"))),
    ("  exact f ", Choice(("exact hx",)), " (by ", Choice(("ring1", "norm_num")), ")"),
    ("  done",),
)


def test_full_rendering_keeps_every_alternative():
    assert render_lines(LINES) == (
        "  have e0 : x = 1 := by first | (linear_combination h) | (linarith)\n"
        "  exact f exact hx (by first | (ring1) | (norm_num))\n"
        "  done"
    )


def test_probe_rendering_tags_every_alternative():
    text = render_lines(LINES, probe=7)
    assert '((linear_combination h); trace "ERSEL:7:0:0")' in text
    assert '((linarith); trace "ERSEL:7:0:1")' in text
    assert '((exact hx); trace "ERSEL:7:1:0")' in text
    assert '((norm_num); trace "ERSEL:7:2:1")' in text


def test_selected_rendering_keeps_only_the_chosen_alternative():
    assert render_lines(LINES, selection={0: 1, 1: 0, 2: 0}) == (
        "  have e0 : x = 1 := by linarith\n  exact f exact hx (by ring1)\n  done"
    )
    # Sites without a selection stay complete.
    assert "first | (ring1) | (norm_num)" in render_lines(LINES, selection={0: 0})


def test_choice_sites_are_counted_in_order():
    assert choice_sites(LINES) == 3


def test_parse_and_resolve_selections():
    output = "\n".join(
        [
            '{"severity":"information","data":"ERSEL:0:0:1","pos":{"line":3,"column":4}}',
            '{"severity":"information","data":"ERSEL:0:1:0","pos":{"line":4,"column":4}}',
            '{"severity":"information","data":"ERSEL:0:1:0","pos":{"line":4,"column":4}}',
            '{"severity":"information","data":"ERSEL:0:2:0","pos":{"line":5,"column":4}}',
            '{"severity":"information","data":"ERSEL:0:2:1","pos":{"line":5,"column":4}}',
            '{"severity":"information","data":"ERSEL:1:0:2","pos":{"line":9,"column":4}}',
            '{"severity":"information","data":"Used 3 heartbeats",'
            '"pos":{"line":1,"column":0}}',
            "not json",
        ]
    )
    selections = parse_selections(output)
    assert selections == {0: {0: {1}, 1: {0}, 2: {0, 1}}, 1: {0: {2}}}
    # A site that chose different alternatives on different runs stays complete.
    assert resolve_selection(selections[0]) == {0: 1, 1: 0}


def test_linear_combination_hint_for_a_chain():
    goal = SymRelation("eq", w, 6 * a + 11)
    hypotheses = [
        ("h1", SymRelation("eq", x, a + 1)),
        ("h2", SymRelation("eq", y, 2 * x)),
        ("h3", SymRelation("eq", z, y + 3)),
        ("h4", SymRelation("eq", w, 3 * z - 4)),
    ]
    hint = linear_combination_hint(goal, hypotheses, [x, y, z, w])
    assert hint is not None
    by_name = dict(hypotheses)
    combination = sum(c * (by_name[n].lhs - by_name[n].rhs) for c, n in hint)
    assert sp.expand(goal.lhs - goal.rhs - combination) == 0
    assert {name for _, name in hint} == {"h1", "h2", "h3", "h4"}


def test_linear_combination_hint_with_a_symbolic_coefficient_and_inverse():
    goal = SymRelation("eq", z * q, 1)
    hypotheses = [("hz", SymRelation("eq", q * z, 1))]
    assert linear_combination_hint(goal, hypotheses, [z]) == [(sp.Integer(1), "hz")]
    goal = SymRelation("eq", y * LeanInv(q), x * LeanInv(q))
    hypotheses = [("hy", SymRelation("eq", y, x))]
    assert linear_combination_hint(goal, hypotheses, [y]) == [(LeanInv(q), "hy")]


def test_no_hint_when_not_an_ideal_member_or_not_an_equation():
    hypotheses = [("h", SymRelation("eq", x, a + 1))]
    assert linear_combination_hint(SymRelation("eq", x, a + 2), hypotheses, [x]) is None
    assert linear_combination_hint(SymRelation("le", x, a + 1), hypotheses, [x]) is None
    assert linear_combination_hint(SymRelation("eq", a, a), [], []) == []
    inequality = [("h", SymRelation("le", x, a))]
    assert linear_combination_hint(SymRelation("eq", x, x), inequality, [x]) == []
