# Interface refinement

Updated 18 December 2026. The existing QueryMind components retain authentication, routes, state, SQL approval, database connections, and model integrations. No new application dependency was added.

## Navigation and dashboard

The sidebar has six main tools: Dashboard, SQL Workspace, Database Map, Table Designer, Practice Mode, and Study Notes. Account settings is reached through the profile control at the bottom. On phones, opening account settings closes the navigation drawer and restores scrolling.

Query History has been removed from navigation, together with its dashboard shortcut. Existing `/history` URLs, query records, and backend endpoints remain supported. Recent query titles and Open buttons still open the corresponding SQL workspace.

The dashboard shows the active database, real connection status, three compact statistics, four workspace tools, and recent queries. The duplicated signed-in banner is removed; the authenticated name remains in the profile. Refresh is a labelled icon button, and Manage database opens the existing settings. Essential loading, empty, error, disconnected, and approval messages remain.

## Backgrounds and themes

The sign-in background uses broad graphite curves with soft edge lighting in dark mode and silver surfaces in light mode. Its slight mouse movement applies only to the background; the form remains fixed. Touch and reduced-motion users receive a static background. The QueryMind mark supplies SVG and ICO browser-tab icons.

Authenticated screens use restrained silver/violet ambient lighting, opaque readable panels, subtle borders, and consistent spacing. The theme switch remains available in the toolbar, sign-in screen, and Appearance settings. The preference is stored locally when storage is available and synchronized between browser tabs.

## Motion

Shared motion styles in `frontend/app/motion.css` provide short page fades, button/tab feedback, drawer and dialog entrances, result arrival, and practice verdict feedback. Dashboard sections have bounded, lightly staggered entrances; tool cards lift two pixels on pointer hover. Study chapter headings and optional notes use the same motion language.

Large layouts fade without transforms so editors, sticky panels, and map canvases retain their positioning. Entrances use backwards fill rather than retaining transforms after completion. Functional progress bars animate their actual values. No decorative animation runs continuously. The system reduced-motion preference disables animations and transitions, including hover transforms.

## Practice and study

Practice has side-by-side progress/daily cards on desktop, stacked cards on phones, and a unified difficulty/search/topic toolbar. The catalog contains 375 core exercises across 69 topics, at least seven per topic, plus due daily releases. Counts and progress come from the API. Twenty-row pages avoid one oversized list. Existing IDs, drafts, daily dates, and grading are preserved; see [practice catalog](PRACTICE_CATALOG.md).

Study Notes retains its 34 chapters, chapter navigation, search, and optional private notes icon. Backend/model diagnostics remain outside the normal account interface; health endpoints and actual integrations are retained.

## Verification and deployment

TypeScript, production build, and the 31-scenario browser regression run passed; two optional real-model scenarios were skipped. Coverage includes the six-link sidebar, profile settings access, phone drawer dismissal, storage restrictions, loading/error recovery, SQL approval, schema tools, grading, notes, both themes, and reduced motion. Separate layout checks covered 320, 390, 1048, and 1440 pixels.

Live verification after [the navigation deployment](https://github.com/PriyansuDhami/QueryMind/actions/runs/50243332981) passed all eight existing screen routes, sidebar simplification, finite animation, reduced motion, and mobile settings access. The public app uses Vercel, Render Docker, and persistent Neon databases; it no longer depends on the old PC tunnel. Hosted model/retrieval services and monitor activation remain pending. See [deployment connections](DEPLOYMENT_CONNECTIONS.md) and [verification](VERIFICATION.md) for limits and historical reports.

Screenshots: [desktop dashboard](screenshots/dashboard-overview-desktop.png) and [mobile dashboard](screenshots/dashboard-overview-mobile.png).
