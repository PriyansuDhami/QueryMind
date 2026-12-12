# Interface refinement

The existing QueryMind interface now uses neutral charcoal surfaces, a system font stack, subtle borders, and restrained violet accents. Authentication, routing, database selection, application state, SQL approval, and model integrations remain in the existing components.

The shared stylesheet defines a consistent sidebar, sticky toolbar, control styles, focus indicators, and surface hierarchy. The dashboard groups its live statistics in one panel and arranges workspace links into balanced rows. The SQL editor has a matching Monaco theme. Study navigation and conversation panels use the same palette, and the notes editor remains optional behind its icon.

The update uses existing dependencies and icons. It adds no external fonts, decorative artwork, marketing copy, or synthetic metrics. Mobile layouts retain keyboard focus and contained table/code scrolling. Status colors continue to distinguish connection, success, and error states.

## Checks

TypeScript and the production build pass. All 20 browser checks passed against an isolated Docker API, including both opt-in live-model checks. The suite covers session handling, unavailable/disconnected dashboard states, real statistics, desktop/mobile navigation, SQL writes and permission checks, schema tools, CSV/chart actions, migration drafts, practice samples and grading, daily questions, notes persistence/isolation, and real Ollama generation/explanation.

The assistant browser helper now waits for the editor controls before choosing an editor mode, avoiding a hydration timing race on remote deployments. The standalone live-service verification script uses fresh HTTP connections around long model calls and never retries a possibly completed mutation.

Live verification on 12 December 2026 covered seven browser scenarios on the Vercel demo: connection switching and SQL permissions, approved real-model SQL generation, study navigation, mobile study layout, private optional notes, notes failure recovery, and the complete workspace journey through practice grading and history. All passed. The workspace journey initially stalled during navigation to Practice Mode; its trace showed no application exception, and an isolated rerun passed. A subsequent deployment log scan found no server-error requests in the preceding ten minutes.

The demo uses a separate Docker data volume. Its temporary API tunnel and Docker must remain running for online features; restarting the tunnel requires updating the Vercel API destination and rebuilding.

Current screenshots are in [screenshots](screenshots/), including the [desktop dashboard](screenshots/dashboard-overview-desktop.png), [mobile dashboard](screenshots/dashboard-overview-mobile.png), and [SQL workspace](screenshots/assistant-conversation.png).


## Light and dark themes

The toolbar and sign-in screen include an accessible theme switch. Settings includes an Appearance control. Dark remains the default; the choice is saved in browser storage, applied before the first paint, and synchronized between tabs. Shared semantic colors cover cards, forms, statuses, study notes, charts, the React Flow map, and Monaco. Switching themes preserves the SQL draft.

Settings now keeps account details, appearance, and functional database controls. Service/model/Redis diagnostics, environment configuration, session implementation details, and repeated toolbar/map text have been removed from the normal interface. Health endpoints, backend integrations, and SQL approval remain available.

Verification: TypeScript and production build passed. Both new theme browser checks and the existing desktop/mobile workspace journeys passed against the isolated Docker API (four scenarios). Checks include persistence, tab synchronization, keyboard switching, light Monaco/map styling, SQL draft preservation, navigation, execution, grading and sign-out. An earlier run against the local Windows bind-mounted API hit data-file errors; isolated-volume checks passed. The Windows installer passed its actual read-only prerequisite check and mocked checks for initial configuration, safe reruns, readiness failure, and occupied ports. Installation on a fresh Windows PC has not been exercised.

Both theme scenarios also passed on the updated Vercel deployment. The first desktop attempt stalled while fetching the editor chunk; the rerun passed without an application change.


## Motion and information density

The interface now pairs neutral surfaces and the existing violet brand accent with restrained green operational states. Dashboard numbers use neutral text, progress uses green, active navigation uses a defined surface, and panels have minimal depth. Short transitions respond to hover/press, drawer opening, result arrival and dialogs. Content appears at full contrast; it does not fade through an unreadable state. System reduced-motion preferences disable animations and transitions.

Repeated page subtitles, metric captions in normal states, raw database IDs in history, and implementation jargon in the designer were removed. Loading, empty, disconnected, error and approval messages remain. Workspace links have short functional descriptions. Both themes, phone navigation, optional notes and actual model integrations remain available, with no new application dependencies.

TypeScript and the production build passed. The first browser regression run passed 25 of 26 scenarios and exposed a drawer-focus regression caused by transitioning visibility. That transition was removed while retaining transform animation; all four motion/mobile/map scenarios passed their targeted recheck. Actual models passed both opt-in checks. The separate table/map/CSV portability journey passed against the public site and the refined production build. See EXPORT_AND_REUSE.md for the supported manual transfer and current export limitations.
