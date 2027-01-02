# Product capability tree

Define what the product lets each actor accomplish before assigning implementation modules.

## Selection and boundaries

Select for every new or changed user capability. Record the request, actors, current behavior evidence, intended outcome, and explicitly excluded capabilities. This is a behavior decomposition, not a directory tree.

Maintain an exclusion register naming each capability that is out of scope, the request or system evidence for that boundary, and the responsible reviewer. Distinguish an exclusion from a blocked required outcome. Check exclusions against actor goals and dependent capabilities so no necessary recovery or permission path is silently removed.

## Capability ownership

| Capability name | Parent capability | Actor and goal | Observable success | Failure and recovery | Scenario source |
|---|---|---|---|---|---|
| {exact name} | {root or exact parent} | {actor/task} | {result} | {visible failure/recovery} | {absolute path and scenario} |

Include authorization, cancellation, timeouts, data loss prevention, and dependency failures where they affect the actor. Give every leaf an outcome and owner; explain any shared capability once rather than duplicating it under several parents.

## Acceptance boundary

State the entry condition and terminal result of each use case. Map leaves to architecture nodes by reference, not by adding technology to this tree. Record changed versus preserved behavior and the evidence proving preservation.
## Canonical names

Record a canonical name table for the repository, workspace directory, compose project, container and service; scan for every retired name and require zero occurrences before implementation closes.


## Required diagrams

Create a **product tree** diagram containing the root, named capabilities, and parent-child edges. Create a **sequence** diagram per use case showing actor, product boundary, success, denial, timeout, and recovery interactions.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Binary validation gates

Before approval, bind a capability/scenario check to an existing project command: record its absolute working directory, exact command, source definition path:line, and expected exit/output. If no check exists, name the planned check and block execution until implemented; do not invent an executable. Required result: exit 0, every leaf mapped, zero orphan or missing negative scenarios. Run the diagram gates from `AGENTS.md` section 8.4 Diagrams and record their exact commands/results.

## Negative requirements

No capability may be silently removed, granted to an unauthorized actor, or declared complete from a module existing. A scenario without a terminal observable result fails acceptance.

## Evidence and review

Record source paths/URLs, known facts, unresolved questions and their verifier, selected template source/destination, and the Plannotator decision. End the completed document with the Diagrams table required by `AGENTS.md` section 8.4 Diagrams.
