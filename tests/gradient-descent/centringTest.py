from checkpy import *

import re

only("centring.py")
download("yearly_avg_temp.csv", "https://github.com/spcourse/gradient-descent/raw/main/read-data/yearly_avg_temp.csv")
monkeypatch.patchMatplotlib()

import matplotlib.pyplot as plt

MEAN_YEAR = 1963
W_CENTRED = 0.019006      # fit(years_c, avg_txs, 0, 0, 10000, 1e-5)
B_CENTRED = 13.600110
W_RAW = 0.006932          # fit(years, avg_txs, 0, 0, 10000, 1e-9)

# a small case to call fit with directly
S_XS = [1.0, 2.0, 3.0, 4.0]
S_YS = [3.0, 5.0, 8.0, 9.0]
S_ARGS = (S_XS, S_YS, 0, 0, 3, 0.01)


def readData():
    years, temps = [], []
    with open("yearly_avg_temp.csv") as f:
        f.readline()
        for line in f:
            parts = line.split(",")
            years.append(int(parts[0]))
            temps.append(float(parts[2]))
    return years, temps


def referenceFit(xs, ys, w, b, n, lr):
    N = len(xs)
    mses = []
    for _ in range(n):
        errors = [y - (w * x + b) for x, y in zip(xs, ys)]
        grad_w = -sum(e * x for e, x in zip(errors, xs))
        grad_b = -sum(errors)
        w = w - lr * grad_w
        b = b - lr * grad_b
        mses.append(sum((w * x + b - y) ** 2 for x, y in zip(xs, ys)) / N)
    return w, b, mses


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


def numberAfter(label, text):
    """The number printed after label, or None."""
    match = re.search(re.escape(label) + r"\s*(-?\d+(?:\.\d+)?)", text)
    return float(match.group(1)) if match else None


def requireLines(lines, call):
    output = outputOf()
    for line in lines:
        if line not in output:
            raise AssertionError(
                f"The output should contain the line '{line}'.\n"
                f"Print the result of {call} as shown on the page."
            )


def allAxes():
    """Run the student's file and return every axes it drew on."""
    getModule()
    return [ax for num in plt.get_fignums() for ax in plt.figure(num).axes]


@test(timeout=60)
def definesFit():
    """defines the function fit(xs, ys, w_start, b_start, n_iterations, learning_rate)"""
    if "fit" not in static.getFunctionDefinitions():
        raise AssertionError("Define a function called fit. Copy it from your gradient_descent.py.")
    n = len(getFunction("fit").arguments)
    if n != 6:
        raise AssertionError(
            f"fit should take 6 parameters (xs, ys, w_start, b_start, n_iterations, learning_rate), yours takes {n}."
        )


@passed(definesFit, timeout=60, hide=False)
def fitSmallCase():
    """fit computes the right w, b and MSEs for a small data set"""
    xs, ys = list(S_XS), list(S_YS)
    result = getFunction("fit")(xs, ys, *S_ARGS[2:])
    if xs != S_XS or ys != S_YS:
        raise AssertionError("fit changes the lists xs or ys it gets. Leave them as they are.")
    if not (isinstance(result, tuple) and len(result) == 3 and isinstance(result[2], list)):
        raise AssertionError(f"fit should return three values: w, b, mse_list.\nIt returned: {result!r}")
    w, b, mses = result
    want = referenceFit(*S_ARGS)
    if not (close(w, want[0]) and close(b, want[1]) and len(mses) == len(want[2])
            and all(close(m, n) for m, n in zip(mses, want[2]))):
        raise AssertionError(
            "fit does not give the same result as in Gradient Descent.\n"
            "Copy fit from your gradient_descent.py: run checkpy gradient_descent to check it there."
        )


@passed(fitSmallCase, timeout=60, hide=False)
def printsRawYears():
    """prints the result of fit(years, avg_txs, 0, 0, 10000, 1e-9)"""
    requireLines(["w = 0.006932", "b = -0.000006", "MSE = 0.7357"], "fit(years, avg_txs, 0, 0, 10000, 1e-9)")


@test(timeout=60)
def centresYears():
    """makes a list years_c with the years centred around their mean"""
    module = getModule()
    if not hasattr(module, "years_c"):
        raise AssertionError("Make a list called years_c with the centred years.")
    years_c = module.years_c
    years, _ = readData()
    if not isinstance(years_c, list) or len(years_c) != len(years):
        raise AssertionError(f"years_c should be a list with {len(years)} numbers, one for every year.")
    shift = years[0] - years_c[0]
    if not all(close(y - c, shift) for y, c in zip(years, years_c)):
        raise AssertionError("years_c should hold every year minus the same number, in the same order as years.")
    if not close(shift, MEAN_YEAR):
        raise AssertionError(
            f"years_c should be centred around the mean year, so its mean is 0.\n"
            f"You subtracted {shift:g} from every year, so the mean of years_c is {MEAN_YEAR - shift:g}."
        )


@passed(fitSmallCase, centresYears, timeout=60, hide=False)
def printsCentred():
    """prints the result of fit(years_c, avg_txs, 0, 0, 10000, 1e-5)"""
    requireLines(["w = 0.019006", "b = 13.600110", "MSE = 0.5458"], "fit(years_c, avg_txs, 0, 0, 10000, 1e-5)")


@passed(printsCentred, timeout=60, hide=False)
def printsRealYears():
    """prints the mean year, the warming per century and the prediction for 2050"""
    output = outputOf()

    mean = numberAfter("Mean year:", output)
    if mean is None:
        raise AssertionError("Print the mean year as shown on the page: 'Mean year: ...'.")
    if round(mean) != MEAN_YEAR:
        raise AssertionError(f"The mean year should be {MEAN_YEAR}, you print {mean:g}.")

    century = numberAfter("Warming per century:", output)
    if century is None:
        raise AssertionError("Print the warming per century as shown on the page: 'Warming per century: ...°C'.")
    if abs(century - 100 * W_RAW) < 0.006:
        raise AssertionError(
            f"Your warming per century is {century:.2f}°C, which comes from w of the fit on the raw years.\n"
            "Use w of the centred fit: that one has converged."
        )
    if abs(century - W_CENTRED) < 0.006:
        raise AssertionError(
            f"Your warming per century is {century:.2f}°C, but w is the warming per year.\n"
            "How much does it warm in 100 years?"
        )
    if abs(century - 100 * W_CENTRED) > 0.006:
        raise AssertionError(f"The warming per century should be {100 * W_CENTRED:.2f}°C, you print {century:g}.")

    predicted = numberAfter("Predicted for 2050:", output)
    if predicted is None:
        raise AssertionError("Print the prediction for 2050 as shown on the page: 'Predicted for 2050: ...°C'.")
    want = W_CENTRED * (2050 - MEAN_YEAR) + B_CENTRED
    if abs(predicted - (W_CENTRED * 2050 + B_CENTRED)) < 0.006:
        raise AssertionError(
            f"You predict {predicted:.2f}°C for 2050.\n"
            "The model was trained on centred years, so centre 2050 before you put it into the line."
        )
    if abs(predicted - want) > 0.006:
        raise AssertionError(f"The prediction for 2050 should be {want:.2f}°C, you print {predicted:g}.")


@test(timeout=60)
def showsGraph():
    """the program shows the graph or saves it to a file"""
    calls = static.getFunctionCalls()
    if not any(c.endswith("show") or c.endswith("savefig") for c in calls):
        raise AssertionError("Show the graph with plt.show(), or save it with plt.savefig().")


@passed(showsGraph, printsCentred, timeout=60, hide=False)
def plotsLineOnData():
    """plots the centred fit on top of the data, with the real years on the x-axis"""
    years, temps = readData()
    data = sorted(zip(years, temps))
    centred = sorted((y - MEAN_YEAR, t) for y, t in data)

    def points(collection):
        return sorted((float(x), float(y)) for x, y in collection.get_offsets())

    def same(a, b):
        return len(a) == len(b) and all(close(p[0], q[0]) and close(p[1], q[1]) for p, q in zip(a, b))

    def onLine(line, shift):
        xs, ys = line.get_xdata(), line.get_ydata()
        return len(xs) >= 2 and len(set(map(float, xs))) >= 2 and all(
            abs(float(y) - (W_CENTRED * (float(x) - shift) + B_CENTRED)) < 1e-3 for x, y in zip(xs, ys)
        )

    axes = allAxes()
    for ax in axes:
        if any(same(points(c), data) for c in ax.collections) and any(onLine(l, MEAN_YEAR) for l in ax.get_lines()):
            return
    for ax in axes:
        if any(same(points(c), centred) for c in ax.collections) or any(onLine(l, 0) for l in ax.get_lines()):
            raise AssertionError(
                "Your plot has the centred years on the x-axis.\n"
                "Plot the data and the line against the real years (1901-2025)."
            )
    raise AssertionError(
        "No plot found of the data with the line of the centred fit.\n"
        "Plot the years and temperatures as points, and the line w · (year - 1963) + b on top of them."
    )
