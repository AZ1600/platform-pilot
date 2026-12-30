import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import App from "../App";

const responses = {
  "/pods": [],
  "/deployments": [
    { name: "web", namespace: "default", status: "Available" },
    { name: "web", namespace: "payments", status: "Degraded" },
  ],
  "/nodes": [],
  "/namespaces": [],
};

beforeEach(() => {
  sessionStorage.setItem("platformpilot_api_token", "test-token");
  window.history.pushState({}, "", "/nodes");
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url) => Response.json(responses[new URL(url).pathname] ?? {}))
  );
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("the shortcut opens the palette and Enter opens the chosen deployment", async () => {
  render(<App />);
  fireEvent.keyDown(window, { key: "k", metaKey: true });

  const palette = within(
    await screen.findByRole("dialog", { name: "Command palette" })
  );
  fireEvent.change(palette.getByRole("textbox"), { target: { value: "payments" } });
  await palette.findByRole("button", { name: /web.*payments/ });
  fireEvent.keyDown(window, { key: "Enter" });

  await waitFor(() =>
    expect(window.location.pathname).toBe("/deployments/payments/web")
  );
  expect(screen.queryByRole("dialog")).toBeNull();
});
