# Verifier specification

A schedule maps every day to a list of unique worker IDs. Allowed workers are A, B, C, D. A cannot work at night; B and C cannot share a shift; each worker has at least one day off in the schedule horizon. Reject unknown worker IDs, duplicate assignments, missing shifts and unknown days. Rule extraction must be reviewed separately against the original task.

A passing schedule demonstrates feasibility under these constraints. It does not prove optimality. Budget exhaustion does not prove infeasibility. Measure verifier false acceptance and false rejection against a separate gold set.
