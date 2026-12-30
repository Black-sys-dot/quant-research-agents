"""Works out an experiment's score a second time, in plain Python.

It shares no code with experiment.py and uses no numpy, pandas or scikit-learn. If both
programs give the same score, a calculation mistake is unlikely.
"""
import math

START, MIDDLE, END, LONGEST_GAP, DEPTH, SMALLEST_GROUP = 0.6, 0.8, 1.0, 7, 3, 100


def recalculate(dates, closes, clues, target, model, period="validation"):
    """dates: datetime objects; clues: a list of lists. Returns better_by for that period."""
    moves = [math.nan] + [closes[i] / closes[i - 1] - 1 for i in range(1, len(closes))]
    if target == "next_size":
        moves = [abs(m) for m in moves]

    def rows(first, last):
        found = []
        for day in range(max(first, 20), last - 1):   # day 20 is the first with 20 known moves
            clue = [c[day] for c in clues]
            if (dates[day + 1] - dates[day]).days <= LONGEST_GAP and all(map(math.isfinite, clue)):
                found.append((clue, moves[day + 1], math.fsum(moves[day - 19:day + 1]) / 20))
        return found

    total = len(closes)
    training = rows(0, int(START * total))
    judged = rows(int(START * total), int(MIDDLE * total)) if period == "validation" else rows(int(MIDDLE * total), int(END * total))
    average = mean([truth for _, truth, _ in training])
    use_recent = mean([(t - recent) ** 2 for _, t, recent in training]) < mean([(t - average) ** 2 for _, t, _ in training])
    pairs = [(clue, truth) for clue, truth, _ in training]
    predict = line(pairs) if model == "linear_regression" else tree(pairs, DEPTH)
    model_error = mean([(truth - predict(clue)) ** 2 for clue, truth, _ in judged])
    guess_error = mean([(truth - (recent if use_recent else average)) ** 2 for _, truth, recent in judged])
    return 1 - model_error / guess_error


def mean(numbers):
    return math.fsum(numbers) / len(numbers)


def line(pairs):
    """Ordinary least squares: solve the normal equations by elimination."""
    size = len(pairs[0][0])
    middle, centre = [mean([x[i] for x, _ in pairs]) for i in range(size)], mean([y for _, y in pairs])
    table = [[math.fsum((x[i] - middle[i]) * (x[j] - middle[j]) for x, _ in pairs) for j in range(size)]
             + [math.fsum((x[i] - middle[i]) * (y - centre) for x, y in pairs)] for i in range(size)]
    for i in range(size):
        best = max(range(i, size), key=lambda r: abs(table[r][i]))
        table[i], table[best] = table[best], table[i]
        for r in range(size):
            if r != i:
                share = table[r][i] / table[i][i]
                table[r] = [a - share * b for a, b in zip(table[r], table[i])]
    weights = [table[i][-1] / table[i][i] for i in range(size)]
    return lambda clue: centre + math.fsum(w * (c - m) for w, c, m in zip(weights, clue, middle))


def tree(pairs, depth):
    """At each step, try every split of every clue and keep the one that leaves the smallest squared errors."""
    count, total = len(pairs), math.fsum(y for _, y in pairs)
    best = (total ** 2 / count + 1e-15, None, None)
    if depth:
        for clue in range(len(pairs[0][0])):
            ordered, left = sorted((x[clue], y) for x, y in pairs), 0.0
            for i in range(1, count):
                left += ordered[i - 1][1]
                if SMALLEST_GROUP <= i <= count - SMALLEST_GROUP and ordered[i][0] > ordered[i - 1][0]:
                    good = left ** 2 / i + (total - left) ** 2 / (count - i)
                    if good > best[0]:
                        best = (good, clue, (ordered[i][0] + ordered[i - 1][0]) / 2)
    if best[1] is None:
        return lambda clue: total / count
    _, which, level = best
    low, high = (tree([p for p in pairs if (p[0][which] <= level) == side], depth - 1) for side in (True, False))
    return lambda clue: low(clue) if clue[which] <= level else high(clue)
