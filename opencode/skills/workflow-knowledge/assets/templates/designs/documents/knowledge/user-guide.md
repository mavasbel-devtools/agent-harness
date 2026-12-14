# Task-oriented user guide design

Enable a user to complete a supported task and recover when its expected result does not occur.

## Guide selection and task

Select when users need a new or changed task procedure. Name audience/prior knowledge, goal, supported product versions/platforms, prerequisites/access, journey authority, guide destination, and out-of-scope tasks. Keep product behavior in its contract; this guide explains how to use it.

## Task walkthrough

For each task, provide starting state, safe sample input, exact action, visible expected result, and next step. Introduce terms where used, show one complete worked example, and distinguish mandatory actions from options. Verify screenshots and UI labels against the actual version.

## Recovery paths

| Observable problem | Safe diagnostic step | User recovery | When to stop | Support evidence to collect |
|---|---|---|---|---|
| <symptom> | <action> | <steps> | <condition> | <redacted evidence> |

Explain cancellation, undo limits, data retention, permission requests, and irreversible confirmation before the relevant action. Provide accessible alternatives for interactions and text equivalents for screenshots.

## Required diagrams

Retain this design's editable .drawio source and matching .drawio.svg export; apply AGENTS.md section 8.4.

Create a **flowchart** main diagram of the task from prerequisites through decisions, success, cancellation, and recovery. Add a **state** diagram when users must understand persisted statuses. Apply AGENTS.md section 8.4 source/export, design-directory storage, embeds, inventory, and gates.

## Walkthrough validation gates

Bind actual task-smoke/E2E and guide-link/example checks to inspected project definitions. Record absolute working directory, exact command, definition path:line, supported environment, example fixtures, expected exit/output. Require exit 0, worked example reproduces the stated result, recovery cases pass, and all links/screenshots match the declared version. Missing checks block validated-guide claims until implemented. Record section 8.4 diagram gates.

## Negative requirements

No unsupported feature promise, secret/personal data in examples, inaccessible image-only instruction, or instruction to repeat a destructive action. Exercise invalid input, missing access, unavailable dependency, timeout, and cancellation. Retain tester observations, open verifiers, review verdict, and final Diagrams table.
