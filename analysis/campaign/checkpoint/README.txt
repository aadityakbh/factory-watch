Matched practice on seed 950356627, Factorio 2.1.28

From the repository root, run python3 analysis/campaign/verify.py checkpoint.
The fresh run began at the original opening. The other run reused the archived
prefix ending at tick 167728. The verifier concatenates the two raw log streams
in order and compares them to the full game. It checks all completed orders
and the 46 one-minute item snapshots from game minutes 60 through 105.

This is an offline check of archived observations. It does not run the engine,
prove a human-independent strategy on a new map, or certify a launch.
