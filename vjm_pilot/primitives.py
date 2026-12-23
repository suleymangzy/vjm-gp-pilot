import numpy as np


ARITY = {
    "add": 2, "sub": 2, "mul": 2, "aq": 2, "max": 2, "min": 2,
    "square": 1, "log": 1, "sqrt": 1, "sin": 1, "cos": 1,
    "abs": 1, "neg": 1,
}
COMMUTATIVE = frozenset(("add", "mul", "max", "min"))
LIMIT = 1e6


def safe(value):
    return np.clip(np.nan_to_num(value, nan=0.0, posinf=LIMIT, neginf=-LIMIT),
                   -LIMIT, LIMIT)


def apply(op, args):
    with np.errstate(all="ignore"):
        if op == "add":
            value = args[0] + args[1]
        elif op == "sub":
            value = args[0] - args[1]
        elif op == "mul":
            value = args[0] * args[1]
        elif op == "aq":
            value = args[0] / np.hypot(1.0, args[1])
        elif op == "max":
            value = np.maximum(*args)
        elif op == "min":
            value = np.minimum(*args)
        elif op == "square":
            value = args[0] ** 2
        elif op == "log":
            value = np.log(np.abs(args[0]) + 1e-6)
        elif op == "sqrt":
            value = np.sqrt(np.abs(args[0]))
        elif op == "sin":
            value = np.sin(np.pi * args[0])
        elif op == "cos":
            value = np.cos(np.pi * args[0])
        elif op == "abs":
            value = np.abs(args[0])
        elif op == "neg":
            value = -args[0]
        else:
            raise ValueError(f"Unknown primitive: {op}")
    return safe(value)
