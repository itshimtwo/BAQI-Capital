# Proposed experiment contract · awaiting owner approval
Use £100 primary capital and £10/50/250/500 sensitivity runs. Use UTC elapsed days of 24 hours, one observation per minute. Record signed approval, release digest, data manifests, cost model and limits before T0. No retrospective threshold changes.

All holdout gates must pass independently.
- Net return after all costs > 0%, maximum peak drawdown ≤ 8%, unannualised mean daily return divided by sample standard deviation ≥ 0.25. Undefined ratios fail.
- Beat both cash and a passive 25% allocation to the same instrument with equal costs. At least 6 of 10 positive days and 20 closed positions.
- Nonnegative in at least 4 of 6 scenario families, loss ≤ 5% in each. At least 3 of 4 sensitivity runs profitable.
- Zero risk breaches or audit gaps, ≥ 99.5% scheduled ticks on time within 10 seconds. Holdout mean daily return no more than 0.5 percentage points below development.
- Missing evidence means inconclusive, never pass. On failure attribute losses by regime, strategy and costs, review outages and propose a fresh controlled run with new unseen data.

Days 1–30 permit daily review. Before day 31 seal image, parameters, model weights and risk configuration read-only on a separate host, revoke deployment access and disable learning. An independent custodian must stream previously inaccessible holdout observations one at a time. No interventions except emergency stop. At day 40 stop, reconcile all fills and score only the sealed window against these gates. Archive evidence externally. This operational isolation and final scorer are release blockers.
