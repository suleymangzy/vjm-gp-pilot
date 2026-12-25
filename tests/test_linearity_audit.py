from scripts.audit_linearity import describe
from vjm_pilot.tree import Node


def test_structural_degeneracies_are_conservative():
    x = Node("x", value=0)
    c = Node("const", value=2.0)
    aq = Node("aq", (x, c))
    assert describe(aq) == ("affine", {"aq"}, ["aq: constant denominator argument"])
    mul = Node("mul", (x, c))
    assert describe(mul)[0] == "affine"
    assert describe(Node("min", (x, x)))[0] == "affine"
    assert describe(Node("max", (x, c)))[0] == "nonlinear"
    assert describe(Node("abs", (x,)))[0] == "nonlinear"
    assert describe(Node("aq", (c, x)))[0] == "nonlinear"
    nested = Node("aq", (Node("sin", (x,)), c))
    assert describe(nested)[0] == "nonlinear"
    assert "aq: constant denominator argument" in describe(nested)[2]
