# V4 metamorphic relations for F1 and F2

V4 solves the candidate on the original instance and on related inputs or a relaxation of its own model. The relation proofs use the input domains and requirements in [D-003](../decisions/D-003-benchmark.md). The reference-free protocol and solver outcomes are in [D-005](../decisions/D-005-experiment-protocol.md).

## Preconditions shared by the tests

- Inputs use the schema and assumptions of the selected F1 or F2 variant. In standard costs, a correct model minimizes a finite objective with nonnegative cost coefficients and bounded feasible decisions.
- Transformed data and objective values must remain finite and within the solver's numerical range.
- For a candidate with a declared positive objective unit factor, divide its reported values by that same factor on both inputs. Values are compared with the D-005 absolute and relative tolerances. The comparison margin is `max(1e-6, 1e-5 × max(1, |a|, |b|))`.
- MR1 and MR2 also compare proven statuses, since the maps preserve feasibility and boundedness. The directional checks use a proven base optimum, and MR6 uses a known feasible zero-cost plan. The runner records timeouts, numerical uncertainty, contract failures and inapplicable tests separately from violations.

## Relations and validity

| Relation | Transformation and preconditions | Validity argument |
| --- | --- | --- |
| `MR1_relabel` | Apply bijections of customer and facility labels in F1 and of item labels in F2. Remap every indexed parameter, including F1-b minimum shipments, F2 initial stock and F2-a minimum lots. Remap both endpoints of the F1-a implications and F2-b conflicts. Keep period order, the directions of implications and the cardinality limits. Run on all eight variants. | Under the bijections every feasible solution maps to one with the same cost, and the inverse maps solutions back. The two optima agree. The implementation reverses the label assignments within the existing axes. |
| `MR2_cost_scale` | Multiply every F1 fixed and shipping cost or every F2 setup and holding cost by 2.5. Cost coefficients affect only the objective. Run on all eight variants. | The feasible decisions stay the same, and multiplying every objective value by a positive constant preserves the minimizing decisions and scales the optimum by that constant. A candidate-side minimum-distance solve checks that the original decisions can still be attained at the scaled optimum within tolerance. It uses the scaled model's objective band and the G2 decision-distance tolerance, so it allows tied solutions and changes in auxiliary variables. |
| `MR3_cap_monotone` | Multiply all facility capacities or all period capacities by 1.5. Keep minimum shipments, lots, logical constraints, demand and costs fixed. Run on all eight variants. | Increasing capacities preserves every old feasible plan at its old cost. Capacity-dependent bounds on shipments and setup-linked production also relax. The new optimum is at most the base optimum. |
| `MR4_cost_monotone` | Add one to each cost coefficient. Costs appear only in the objective and multiply nonnegative decisions. Run on all eight variants. | Each feasible plan costs at least as much after the change, over the same feasible set. The new optimum is at least the base optimum. |
| `MR5_lp_bound` | Relax all integer variables of the candidate to continuous variables at the same bounds, including binary bounds. Retain the objective and constraints. Run on all eight variants when the base solve proves optimality. | Every feasible integer point belongs to the relaxation. Therefore the minimum over the relaxation is at most the MILP minimum. A proof of LP infeasibility contradicts a feasible MILP incumbent. A minimization LP that is proved unbounded supplies only a trivial lower bound. |
| `MR6_zero_demand` | Set every demand to zero in F2 and retain initial stock. Run when every item with positive holding cost starts with zero stock. | With no setups or production, each item holds its initial stock in every period. This satisfies balance, capacity, setup limits and incompatibilities. Minimum lots apply only when the item is set up. Nonnegative costs bound the value below by zero when this plan has zero cost. |
| `MR7_dominated_option` | In F1, add a facility with the same capacity and minimum shipment as one existing facility, higher fixed and per-customer costs, and the same outgoing prerequisites if applicable. Keep `K` fixed. In F2, add an item with zero demand and initial stock, strictly higher setup and holding costs, positive capacity use and the same minimum lot as an existing item if applicable. Keep `Q` and `S` fixed. Run on all eight variants. | An old plan extends by keeping the added facility closed or leaving the added item idle. No old obligation requires the new option. The extended plan keeps the original cost, so the new optimum cannot be higher. A costlier facility can still lower the cost by offering extra capacity. |

## Zero-demand boundaries

In the split-shipment equations for F1-base, F1-a and F1-b, zero shipments and all facilities closed would give a zero-cost plan if the schema admitted zero demand. In F1-b, closure also deactivates every minimum shipment. D-003 requires strictly positive demand for all F1 variants. The N1 share formulation uses that domain when it divides by demand. F1-c also requires assignment to an open facility for every customer, which can incur a positive fixed cost even in an extension to zero demand. V4 skips MR6 throughout F1.

In F2, with no demand and no disposal, end-of-period stock is at least the initial stock. The exact zero-demand optimum is `|T| × sum(h[p] × I0[p])`, attained without setup or production. MR6 skips cases where this quantity is positive.

## Evaluation

Each checked base is a G2 eval-pool instance. R uses the random profile. T uses the applicable P1–P7 profiles in round-robin order with a rotated start. The runner logs the base solve, transformed solves, scaling witness and applicability per relation. The same schedule is used for V5, so comparisons at budgets 1, 5, 10 and 25 are paired by model, replicate and instance prefix. Pre-existing G2 oracle labels enter only the summary.

The relations test consequences of the specification. A model can satisfy every relation while encoding a different decision problem. MR5 checks the consistency of the candidate's integer model and relaxation, so an incorrectly continuous candidate can satisfy it with equality.

The MR2 decision witness assumes that a reformulation retains the same admissible optima after uniform scaling. A cost-dependent reduction that preserves the optimum value can choose a different subset of tied optima after scaling.
