# Mobile navigation and personal database maps

The mobile interface now has a compact toolbar, a full-width database selector, and persistent Home, SQL, Practice, and Study navigation. The menu contains the remaining tools, closes with Escape, returns focus to its trigger, and keeps keyboard focus inside while open. Off-screen navigation is hidden from assistive technology. Primary controls have larger touch targets, form text avoids automatic phone zoom, and content leaves room for the bottom navigation.

Dashboard cards use shorter rows and omit repeated descriptions on phones. Recent queries open through their title, with secondary date/action columns hidden. SQL help and connection permissions are expandable. The repeated permissions guidance, redundant chat instructions, and duplicated practice status text were removed. The mobile SQL sidebar is available through Database explorer instead of taking space beside the editor. Study content and actual SQL approval remain intact.

Database Map excludes the installation's default teaching connection. It shows a selection prompt until a user-created or user-provisioned connection is selected. Schema requests include that connection's database ID; stale requests are aborted on switching or refresh. Empty databases and failed requests have explicit states. Only relationships within the returned schema are drawn. No database or table is deleted.

Phones start with a collapsible table list. Diagram view remains available, including schema search, table details, auto layout, and links to designer drafts. Desktop users can choose either view. The map no longer includes the decorative minimap.

## Current navigation update — 18 December 2026

The main sidebar now has six tools: Dashboard, SQL Workspace, Database Map, Table Designer, Practice Mode, and Study Notes. Query History and the duplicate Settings entry are removed. Account settings is available through the profile control at the bottom of the menu; selecting it closes the phone drawer and restores page scrolling. Recent query titles still reopen their SQL workspace.

The dashboard omits the repeated signed-in banner and history shortcut. Practice uses compact progress/daily cards, a grouped filter toolbar, and 20-row pages. Layout checks passed at 320, 390, 1048, and 1440 pixels. The latest full browser run passed 31 scenarios with two optional hosted-model scenarios skipped. Both themes, keyboard navigation, and reduced motion remain supported.

## Earlier verification report

TypeScript and the optimized production build pass. All 25 browser scenarios passed across the full run and one targeted recheck, including both actual Ollama checks. The initial dashboard keyboard test targeted the secondary Open link hidden on mobile; it was updated to use the visible query title and passed. New scenarios cover 320px/390px layouts, keyboard menu dismissal, quick navigation, personal-schema isolation, table/diagram switching, empty schemas, and failed-schema recovery. Existing SQL, permissions, study, notes, practice, chart/export, theme, and desktop/mobile workspace workflows passed. Failure-recovery scenarios intentionally intercept selected responses; normal workflows use the isolated Docker API and real synthetic user databases.

The backend implementation and authentication were unchanged. Browser runs create synthetic accounts and tables in a separate test data volume.
