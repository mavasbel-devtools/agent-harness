# Research prototype plan

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Select for a bounded feasibility experiment, not an implicit production commitment. Link the research question, evidence sources, competing explanations and adoption decision owner.

## Hypothesis experiment

| Hypothesis | Prototype boundary | Measure | Success threshold | Disposal condition |
|---|---|---|---|---|

## Competing explanations
| Hypothesis/explanation | Predicted observation | Distinguishing intervention/control | Evidence that would falsify it | Unknown/verifier |
|---|---|---|---|---|
| {preferred explanation} | {measurable prediction} | {controlled comparison} | {specific contrary result} | {owner} |
| {alternative explanation} | {different prediction} | {same protocol control} | {contrary result} | {owner} |

## Experiment protocol card
| Protocol field | Completed value |
|---|---|
| Authorized inputs | {provenance, data permission, absolute fixture path/digest} |
| Baseline/control | {exact implementation/environment/version} |
| Independent variable | {one manipulated factor} |
| Fixed conditions | {hardware/runtime/data/load held equal} |
| Measurement command | {working directory, command and output schema} |
| Sample/repetition rule | {count, ordering and predeclared exclusions} |
| Accept/reject/inconclusive rule | {numeric threshold and variance/confidence rule} |
| Spend/time/attempt cap | {maximum and stop command} |
| Writable/untouched systems | {scratch/prototype paths; protected production boundaries} |

## Observation notebook
| Run/input identity | Raw evidence (absolute) | Measured fact | Inference and basis | Alternative still plausible? | Protocol deviation |
|---|---|---|---|---|---|
| {run} | {report} | {value/observation} | {explicit inference or none} | {yes/no and reason} | {none or invalidates comparison} |

Example to adapt: a fast prototype may reflect a smaller dataset rather than the proposed algorithm; the control must use identical input size/distribution.

## Adoption, further work or disposal decision
| Hypothesis result | Decision owner/evidence | Adoptable finding and limits | New implementation scope/approval needed | Retained evidence | Owned disposal paths/commands |
|---|---|---|---|---|---|
| {accepted/rejected/inconclusive} | {decision} | {bounded finding, not production claim} | {new request or none} | {absolute paths/reasons} | {main-session authorized cleanup} |

Map setup, measurement, decision and cleanup to delivery-plan Step contracts. Adoption is not permission to ship the prototype; a rejected hypothesis can still complete a successful experiment.

## Experiment validity and decision checks
| Check | Project command to complete | Expected binary result |
|---|---|---|
| Repeatable result | {fixed-input experiment and comparison} | exit 0; repetitions within declared variance; hypothesis accepted/rejected by exact rule |
| Provenance and bounds | {input/source/cost/time audit} | exit 0; missing source evidence = 0; spend/time within approved caps |
| Decision/disposal | {decision and owned-path inventory check} | exit 0; adopt/reject/unknown recorded; unclassified artifacts = 0 |

Record outputs, limits and green/total. A rejected hypothesis may be a successful experiment; it is not a claim that the proposed solution works.

## Required diagrams

Use **flowchart** for hypothesis → controlled experiment → measurement → accept/reject/unknown → adoption/disposal. The single delivery plan retains its **plan** main diagram.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Invalid-trial and disposal recovery
| Failure or cap reached | Treatment of trial | Safe stop command | Environment restoration | Production-effects check | Evidence to retain |
|---|---|---|---|---|---|
| {noisy result/unavailable source/cap exhaustion} | {inconclusive or invalid with reason} | {command} | {main-session reversal} | {command → unintended effects 0} | {report} |

Cover failed hypothesis, inconclusive/noisy result, unavailable source and time/cost cap exhaustion. Stop at the recorded cap and retain a truthful decision, not repeated trials until success. Name main-session stop/disposal authority and explicit owned-path cleanup/environment restoration commands. Rollback restores the pre-experiment environment and proves zero production effects and absent deleted scratch paths; retain only approved evidence.
