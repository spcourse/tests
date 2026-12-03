from checkpy import *

import ast
import math

only("logistic.py")
monkeypatch.patchMatplotlib()

import matplotlib.pyplot as plt

HOURS = [2.0, 2.5, 6.0, 8.0]
PASSED = [0, 0, 1, 1]
W1, B1 = 1.857401, -7.709851     # fit(hours, passed, 0, 0, 1000, 1)
BOUNDARY = -B1 / W1              # 4.15 hours

# a small case to call fit with directly
S_XS = [1.0, 2.0, 3.0, 5.0]
S_YS = [0, 0, 1, 1]
S_ARGS = (S_XS, S_YS, 0.5, -1.0, 3, 0.5)


def sigmoid(z):
    return 1 / (1 + math.exp(-z))


def referenceFit(xs, ys, w, b, n, lr, mistake=None):
    """Gradient descent as on the page, or with one of the common mistakes."""
    N = len(xs)

    def predict(w, b):
        if mistake == "linear":
            return [w * x + b for x in xs]
        return [sigmoid(w * x + b) for x in xs]

    def loss(w, b):
        total = sum((y - p) ** 2 for p, y in zip(predict(w, b), ys))
        if mistake == "mse":
            return total / N
        return total / 2

    losses = []
    for _ in range(n):
        if mistake == "before":
            losses.append(loss(w, b))
        y_hat = predict(w, b)
        if mistake in ("no_derivative", "linear"):
            d = [p - y for p, y in zip(y_hat, ys)]
        else:
            d = [(p - y) * p * (1 - p) for p, y in zip(y_hat, ys)]
        grad_w = sum(dj * x for dj, x in zip(d, xs))
        grad_b = sum(d)
        if mistake == "mean":
            grad_w, grad_b = grad_w / N, grad_b / N
        elif mistake == "sign":
            grad_w, grad_b = -grad_w, -grad_b
        w = w - lr * grad_w
        if mistake == "new_w":
            grad_b = sum((p - y) * p * (1 - p) for p, y in zip(predict(w, b), ys))
        b = b - lr * grad_b
        if mistake != "before":
            losses.append(loss(w, b))
    return w, b, losses


MISTAKES = {
    "linear": "fit predicts with w·x + b, as in Gradient Descent.\n"
              "Here the prediction goes through the sigmoid: use your predict function.",
    "no_derivative": "Your gradients are missing the factor ŷ(1 - ŷ), the derivative of the sigmoid.\n"
                     "Check the gradients on the page: d = (ŷ - y) · ŷ · (1 - ŷ).",
    "before": "The loss list holds the loss *before* each update.\n"
              "Append the loss after updating w and b, so the last value belongs to the final model.",
    "mean": "Your gradients are divided by the number of points (an average).\n"
            "The gradients on the page are sums: no division by N.",
    "sign": "w and b move the wrong way, so the loss goes up.\n"
            "Check the signs: d = (ŷ - y) · ŷ · (1 - ŷ), and the update is w := w - α · gradient.",
    "new_w": "b is updated with a gradient computed from the new w.\n"
             "Compute both gradients first, with the old w and b, and only then update w and b.",
    "mse": "loss_list holds the mean squared error.\n"
           "It should hold the loss: ½ Σ (y - ŷ)². Use your loss function.",
}


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


def sameFit(got, want):
    w, b, losses = got
    return (close(w, want[0]) and close(b, want[1]) and len(losses) == len(want[2])
            and all(close(m, n) for m, n in zip(losses, want[2])))


def requireFunction(name, params):
    if name not in static.getFunctionDefinitions():
        raise AssertionError(f"Define a function called {name}.")
    n = len(getFunction(name).arguments)
    if n != len(params):
        raise AssertionError(f"{name} should take {len(params)} parameters ({', '.join(params)}), yours takes {n}.")


def allAxes():
    """Run the student's file and return every axes it drew on."""
    getModule()
    return [ax for num in plt.get_fignums() for ax in plt.figure(num).axes]


@test(timeout=60)
def sigmoidWorks():
    """sigmoid(z) returns 1 / (1 + e^-z)"""
    requireFunction("sigmoid", ["z"])
    f = getFunction("sigmoid")
    for z in [0, 3, -1.5]:
        got = f(z)
        if not isinstance(got, (int, float)):
            raise AssertionError(f"sigmoid({z}) should return a number, it returns {got!r}.")
        if close(got, sigmoid(-z)) and z != 0:
            raise AssertionError(
                f"sigmoid({z}) returns {got:.4f}, should be {sigmoid(z):.4f}.\n"
                "Your sigmoid goes the wrong way: check the minus sign in e^-z."
            )
        if not close(got, sigmoid(z)):
            raise AssertionError(f"sigmoid({z}) returns {got:.4f}, should be {sigmoid(z):.4f}.")


@passed(sigmoidWorks, timeout=60, hide=False)
def predictWorks():
    """predict(xs, w, b) returns the predicted probability for every x"""
    requireFunction("predict", ["xs", "w", "b"])
    xs = [1.0, 2.0, 4.0]
    got = getFunction("predict")(xs, 0.5, -1.0)
    want = [sigmoid(0.5 * x - 1.0) for x in xs]
    if xs != [1.0, 2.0, 4.0]:
        raise AssertionError("predict changes the list xs it gets. Leave it as it is.")
    if not isinstance(got, list) or len(got) != len(xs):
        raise AssertionError(f"predict([1.0, 2.0, 4.0], 0.5, -1.0) should return a list of 3 numbers.\nIt returned: {got!r}")
    if all(close(g, 0.5 * x - 1.0) for g, x in zip(got, xs)):
        raise AssertionError("predict returns w·x + b. Put it through your sigmoid function.")
    if not all(close(g, v) for g, v in zip(got, want)):
        wanted = ", ".join(f"{v:.4f}" for v in want)
        raise AssertionError(f"predict([1.0, 2.0, 4.0], 0.5, -1.0) should return [{wanted}].\nIt returned: {got!r}")


@test(timeout=60)
def lossWorks():
    """loss(predictions, targets) returns ½ Σ (y - ŷ)²"""
    requireFunction("loss", ["predictions", "targets"])
    got = getFunction("loss")([0.2, 0.9, 0.6], [0, 1, 1])
    want = 0.105
    if not isinstance(got, (int, float)):
        raise AssertionError(f"loss should return a number, it returns {got!r}.")
    if close(got, 2 * want):
        raise AssertionError("loss([0.2, 0.9, 0.6], [0, 1, 1]) returns 0.21, should be 0.105.\nThe loss has ½ in front of the sum.")
    if close(got, 2 * want / 3) or close(got, want / 3):
        raise AssertionError(f"loss([0.2, 0.9, 0.6], [0, 1, 1]) returns {got:.4f}, should be 0.105.\nThe loss is a sum, not an average: don't divide by N.")
    if not close(got, want):
        raise AssertionError(f"loss([0.2, 0.9, 0.6], [0, 1, 1]) returns {got:.4f}, should be 0.105.")


@test(timeout=60)
def definesFit():
    """defines the function fit(xs, ys, w_start, b_start, n_iterations, learning_rate)"""
    requireFunction("fit", ["xs", "ys", "w_start", "b_start", "n_iterations", "learning_rate"])


@passed(definesFit, timeout=60, hide=False)
def fitSmallCase():
    """fit computes the right w, b and losses for a small data set"""
    xs, ys = list(S_XS), list(S_YS)
    result = getFunction("fit")(xs, ys, *S_ARGS[2:])
    if xs != S_XS or ys != S_YS:
        raise AssertionError("fit changes the lists xs or ys it gets. Leave them as they are.")
    call = "fit({}, {}, {}, {}, {}, {})".format(*S_ARGS)
    if not (isinstance(result, tuple) and len(result) == 3):
        raise AssertionError(f"{call} should return three values: w, b, loss_list.\nIt returned: {result!r}")
    w, b, losses = result
    if not isinstance(losses, list):
        raise AssertionError(f"The third value fit returns should be a list of losses, not {type(losses).__name__}.")
    if len(losses) != S_ARGS[4]:
        raise AssertionError(f"{call} runs {S_ARGS[4]} steps, so loss_list should have {S_ARGS[4]} values. It has {len(losses)}.")

    want = referenceFit(*S_ARGS)
    if sameFit(result, want):
        return
    for mistake, message in MISTAKES.items():
        if sameFit(result, referenceFit(*S_ARGS, mistake=mistake)):
            raise AssertionError(message)
    if close(w, want[0]) and close(b, want[1]):
        raise AssertionError(
            "fit finds the right w and b, but loss_list does not hold the right losses.\n"
            "After every step, append the loss ½ Σ (y - ŷ)² of the new w and b: use your loss function."
        )
    raise AssertionError(
        f"{call} returns w = {w:.6f}, b = {b:.6f}.\n"
        f"Expected w = {want[0]:.6f}, b = {want[1]:.6f}."
    )


@passed(fitSmallCase, timeout=60, hide=False)
def printsPart1():
    """prints the result of fit(hours, passed, 0, 0, 1000, 1) and the decision boundary"""
    output = outputOf()
    for line in ["w = 1.857401", "b = -7.709851", "Loss = 0.001642", "Decision boundary: 4.15 hours"]:
        if line not in output:
            raise AssertionError(
                f"The output should contain the line '{line}'.\n"
                "Print the result of fit(hours, passed, 0, 0, 1000, 1) as shown on the page."
            )


@passed(fitSmallCase, timeout=60, hide=False)
def printsPart3():
    """prints the result of fit with a learning rate of 10"""
    output = outputOf()
    lines = ["w = 11.874999", "Loss = 1.000000"]
    if not all(line in output for line in lines) or not ("b = -0.000000" in output or "b = 0.000000" in output):
        raise AssertionError(
            "The output should contain the lines 'w = 11.874999', 'b = -0.000000' and 'Loss = 1.000000'.\n"
            "Run fit(hours, passed, 0, 0, 1000, 10) and print the result in the same way as in Part 1."
        )


@test(timeout=60)
def showsGraph():
    """the program shows the graph or saves it to a file"""
    calls = static.getFunctionCalls()
    if not any(c.endswith("show") or c.endswith("savefig") for c in calls):
        raise AssertionError("Show the graph with plt.show(), or save it with plt.savefig().")


@passed(showsGraph, printsPart1, timeout=60, hide=False)
def plotsModel():
    """plots the students, the sigmoid curve from 0 to 10 hours and the decision boundary"""
    students = sorted(zip(HOURS, map(float, PASSED)))

    def isStudents(collection):
        points = sorted((float(x), float(y)) for x, y in collection.get_offsets())
        return len(points) == 4 and all(close(p[0], q[0]) and close(p[1], q[1]) for p, q in zip(points, students))

    def isCurve(line):
        xs = [float(x) for x in line.get_xdata()]
        ys = [float(y) for y in line.get_ydata()]
        return len(xs) >= 2 and all(abs(y - sigmoid(W1 * x + B1)) < 1e-3 for x, y in zip(xs, ys))

    def isBoundary(line):
        xs = [float(x) for x in line.get_xdata()]
        return len(xs) == 2 and all(abs(x - BOUNDARY) < 0.01 for x in xs)

    axes = [ax for ax in allAxes() if any(isStudents(c) for c in ax.collections)]
    if not axes:
        raise AssertionError("No plot found with the four students as points. Use plt.scatter(hours, passed).")
    for ax in axes:
        curves = [l for l in ax.get_lines() if isCurve(l)]
        if any(min(l.get_xdata()) <= 0.5 and max(l.get_xdata()) >= 9.5 and len(l.get_xdata()) >= 10 for l in curves) \
                and any(isBoundary(l) for l in ax.get_lines()):
            return
    ax = axes[0]
    curves = [l for l in ax.get_lines() if isCurve(l)]
    if not curves:
        raise AssertionError(
            "The plot with the students has no sigmoid curve of your model.\n"
            "Plot predict(xs, w, b) for many hours between 0 and 10, with the w and b from Part 1."
        )
    if not any(min(l.get_xdata()) <= 0.5 and max(l.get_xdata()) >= 9.5 and len(l.get_xdata()) >= 10 for l in curves):
        raise AssertionError(
            "Your sigmoid curve does not run smoothly from 0 to 10 hours.\n"
            "Make a list of many hours between 0 and 10 (at least 10) and plot predict for those."
        )
    raise AssertionError(
        f"The plot has no vertical line at the decision boundary ({BOUNDARY:.2f} hours).\n"
        "Draw it with plt.axvline(-b / w)."
    )


@test(timeout=60)
def explainsStuck():
    """explains in a comment at the bottom why gradient descent gets stuck"""
    source = static.getSource()
    lines = source.splitlines()
    tree = ast.parse(source)
    last = tree.body[-1] if tree.body else None

    if isinstance(last, ast.Expr) and isinstance(last.value, ast.Constant) and isinstance(last.value.value, str):
        text = last.value.value
    else:
        end = last.end_lineno if last else 0
        text = " ".join(line.strip().lstrip("#") for line in lines[end:] if line.strip().startswith("#"))

    if len(text.split()) < 15:
        raise AssertionError(
            "Explain at the bottom of logistic.py why gradient descent gets stuck with a learning rate of 10.\n"
            "Write it as comment lines starting with #, after the last line of code."
        )
