# Lesson 4: find and count corners.
# Plain-Python version of what the chip does in corner_tracker.v.
#
#   find_corners .. group big turns into corners (with hysteresis)


def find_corners(turn_list, threshold):
    # Purpose: group the big turns into corners. One run of big turns = one corner.
    # A corner starts when the turn goes above threshold and ends only when it
    # drops below HALF the threshold (hysteresis), so a noisy dip in the middle
    # of one corner doesn't make it count twice.
    # Returns the direction number at the middle of each corner.
    #   Example (threshold 30):
    #     turns:  2  5  35  60  22  58  12  3
    #     corner?    .  start ...(22 > 15, still in)... end
    #     -> one corner, in the middle of the run
    n = len(turn_list)
    low = threshold / 2

    # loop 1: find the quietest dot, which is surely not in a corner, and start there
    # (so a corner that crosses direction 0 isn't cut in two)
    start = 0
    for i in range(n):
        if turn_list[i] < turn_list[start]:
            start = i

    # loop 2: go once around the circle from there, marking where each corner starts and ends
    corners = []
    run_start = None
    for step in range(1, n + 1):
        t = turn_list[(start + step) % n]
        if run_start is None and t > threshold:
            run_start = start + step                  # a corner starts
        elif run_start is not None and t < low:
            run_end = start + step - 1                # the corner ended on the dot before
            corners.append(((run_start + run_end) / 2) % n)
            run_start = None
    return corners
