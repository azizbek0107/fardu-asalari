import { setupServer } from "msw/node";

/** Network boundary for component tests only. Full-stack behaviour is covered by Playwright. */
export const server = setupServer();

export const url = (path) => `*/api/v1${path}`;
