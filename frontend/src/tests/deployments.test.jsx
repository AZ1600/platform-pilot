import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import DeploymentDetails from "../pages/DeploymentDetails";
import Deployments from "../pages/Deployments";
import { getDeployment } from "../services/api";

const deployments = [
  { name: "web", namespace: "default", replicas: 1, ready: 1, available: 1 },
  { name: "web", namespace: "payments", replicas: 3, ready: 1, available: 1 },
];
const request = vi.fn();

beforeEach(() => {
  sessionStorage.setItem("platformpilot_api_token", "test-token");
  request.mockReset();
  vi.stubGlobal("fetch", request);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("deployments that share a name link to their own namespace", async () => {
  request.mockResolvedValue(Response.json(deployments));
  render(<Deployments />, { wrapper: MemoryRouter });

  const links = await screen.findAllByRole("link", { name: "web" });

  expect(links.map((link) => link.getAttribute("href"))).toEqual([
    "/deployments/default/web",
    "/deployments/payments/web",
  ]);
});

test("the details page asks for the deployment in the URL's namespace", async () => {
  request.mockResolvedValue(
    Response.json({ ...deployments[1], pods: ["web-1"], conditions: [] })
  );
  render(
    <MemoryRouter initialEntries={["/deployments/payments/web"]}>
      <Routes>
        <Route
          path="/deployments/:namespace/:deploymentName"
          element={<DeploymentDetails />}
        />
      </Routes>
    </MemoryRouter>
  );

  const pod = await screen.findByRole("link", { name: "web-1" });

  expect(request.mock.calls[0][0]).toMatch(/\/deployments\/payments\/web$/);
  expect(pod.getAttribute("href")).toBe("/pods/payments/web-1");
});

test("an API error reaches the page as a readable message", async () => {
  request.mockResolvedValue(
    Response.json({ detail: "Kubernetes resource not found." }, { status: 404 })
  );

  await expect(getDeployment("payments", "missing")).rejects.toThrow(
    "Kubernetes resource not found."
  );
});
