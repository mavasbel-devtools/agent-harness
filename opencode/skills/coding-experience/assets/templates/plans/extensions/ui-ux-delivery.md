# UI/UX delivery plan

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Select for changes to screens, components, navigation or interaction. Load `ui-ux-pro-max` and select UI/UX, design-system, screen/component, accessibility and interaction scenario artifacts; add content and visual-regression artifacts when their trigger applies.

## Interaction release

| User job | Flow | Screen/component | Accessibility criterion | Validation |
|---|---|---|---|---|

## Screen and state delivery inventory
| User job/screen | Component and design-system authority | State | Entry/exit event | Visible content/actions | Data preserved | Implementation/test paths |
|---|---|---|---|---|---|---|
| {screen/job} | {absolute spec/token paths} | {idle/loading/empty/error/success} | {event} | {defined labels/actions} | {input/draft rule} | {absolute paths} |

Record one row per applicable screen state; add a justified exclusion rather than silently omitting empty/error/loading behavior. Reference selected `ui-ux-pro-max` guidance in the experience design, not a competing token definition here.

## Device, viewport and input matrix
| Screen/state | Browser/device/version | Viewport/zoom | Input mode | Responsive expectation | Visual tolerance authority | Evidence |
|---|---|---|---|---|---|---|
| {inventory row} | {verified target} | {width/height; zoom} | {keyboard/pointer/touch/assistive} | {reflow/navigation/actions} | {approved baseline/criterion} | {report/screenshot} |

## Focus and announcement transitions
| Action/state transition | Initial focus | Keyboard operation/order | Expected next/restored focus | Accessible name/role | Announcement text/timing | Verification procedure/result |
|---|---|---|---|---|---|---|
| {open/close dialog, submit error, load complete} | {element} | {keys/order} | {element or logical destination} | {contract} | {exact message/trigger} | {recorded keyboard and screen-reader result} |

Example to adapt: failed submission keeps entered values, identifies the invalid field, and moves or retains focus according to the screen contract; visual error text alone is not proof of an announcement.

## Error, timeout and cancellation recovery
| Screen/stimulus | Error/loading content | Reachable recovery action | Focus/announcement | Draft/persistent state | Expected retry/cancel result | Negative scenario |
|---|---|---|---|---|---|---|
| {timeout/validation/denied access} | {defined message and state} | {retry/back/cancel} | {transition row} | {preserved/cleared with reason} | {no duplicate operation; bounded wait} | {case path} |

## UI exposure and task acceptance
| Screen/slice | User task and success criterion | Accessibility criterion | Required device/state evidence | Step contract | Exposure/withdrawal command |
|---|---|---|---|---|---|
| {slice} | {completion target and observation method} | {measurable standard} | {matrix rows} | {title with writable style/UI/test scope} | {main-session action} |

Order token/component work before screen integration, then complete accessibility, visual and usability validation before exposure. Preserve unrelated journeys and avoid speculative exposure infrastructure.

## Experience release decisions
| Check | Project command/procedure to complete | Expected binary result |
|---|---|---|
| Keyboard and assistive use | {automated checks plus recorded keyboard/screen-reader scenarios} | exit 0; criterion violations = 0; every declared focus/announcement outcome passes |
| Responsive and visual state | {named viewport/state comparisons} | exit 0; unapproved diffs/overflow/hidden actions = 0 under declared tolerance |
| Task and error recovery | {user-task and negative interaction suite} | exit 0; task success meets exact target; failures = 0; entered data preserved as specified |

Record browser/device/viewport evidence, numeric thresholds/tolerances and gates green/total. Manual procedures need explicit pass/fail observations; an automated scan alone does not prove screen-reader behavior.

## OpenPencil UI visuals

Every UI visual in this plan is authored with the `open-pencil` MCP server; drawio is reserved for diagrams through `coding-diagrams` and is never a UI substitute, and hand-written SVG or ad-hoc HTML/CSS mockups are also forbidden. Call `get_authoring_reference` before writing design JSX and inspect existing documents with `list_documents`, pages with `list_pages` and masters with `get_page_tree` before edits; change only authorized pages, frames or overrides. Save each `.fig` source inside the project workspace, export review evidence from OpenPencil and list every visual below with its document path, page ID, frame ID, exported evidence paths and authoring-reference evidence. Missing OpenPencil MCP, authoring reference or export blocks the visual step and leaves no substitute artifact. Exports are design and review evidence; they never replace runtime visual, interaction or assistive-technology gates.

| Planned UI visual | `.fig` document path | Page ID | Frame ID | Exported evidence paths | Authoring reference evidence | Gate |
|---|---|---|---|---|---|---|
| {screen or component visual} | {workspace .fig path} | {page id} | {frame id} | {png or svg paths} | {reference evidence} | {export inspection and runtime evidence commands} |
## OpenPencil page and frame inventory gate

Before design export, check every page and frame against the canonical page number, screen identity, modal-as-state frame, dimension, pagination and orphan rules; a missing screen, orphan page, pass-through screen or mismatched modal dimension blocks delivery.

## Component reuse and sync gate

Keep one component per screen or block with no duplicate component; reuse the shared component. Record the design digest and code commit before sync, and run visual regression against the updated design after sync.


## Required diagrams

Use **flowchart** for user tasks, navigation decisions and error recovery; **state** for screen/component idle/loading/empty/error/success/focus states; **sequence** per boundary-crossing use case where asynchronous interaction matters. Wireframes are supporting experience artifacts, not a new permitted diagram kind. Main plan is **plan**.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Previous-experience restoration
| Failed criterion | Safe exposure state | Prior UI/token artifact | Main-session restoration command | Data compatibility limit | Focus/device/journey recheck |
|---|---|---|---|---|---|
| {unreachable control or lost draft} | {hold/withdraw slice} | {identity} | {command} | {stored state compatibility} | {checks → violations 0} |

Cover keyboard-only use, lost focus, narrow viewport, zoom, long/localized content, validation failure, dependency timeout and cancellation as relevant. Require reachable recovery controls, announced errors and preserved input according to the screen contract. Name main-session exposure disable/previous UI artifact restoration commands and token/data compatibility limits; verify old journeys, focus behavior and responsive states after rollback. Do not silently accept accessibility regressions in exchange for visual similarity.
