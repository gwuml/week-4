// Fixture mode runs the UI against the bundled deterministic fixture instead of
// the live API. It is for isolated component work and the Playwright suite only.
// Production builds default to live mode, require authentication, and never fall
// back to fixture data silently.
export const FIXTURE_MODE = import.meta.env.VITE_APEX_FIXTURES === "1";

export const DATA_SOURCE_LABEL = FIXTURE_MODE ? "fixture data" : "live data";
