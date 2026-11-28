import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { App } from "./App";
import { api } from "./api";
import {
  sampleActivity,
  sampleDetail,
  sampleHandlers,
  sampleQueue,
} from "./sample";

vi.mock("./api", () => ({
  api: {
    queue: vi.fn(),
    claim: vi.fn(),
    activity: vi.fn(),
    handlers: vi.fn(),
    instructions: vi.fn(),
    signOff: vi.fn(),
  },
}));

const mockQueue = vi.mocked(api.queue);
const mockClaim = vi.mocked(api.claim);
const mockActivity = vi.mocked(api.activity);
const mockHandlers = vi.mocked(api.handlers);
const mockInstructions = vi.mocked(api.instructions);

beforeEach(() => {
  vi.clearAllMocks();
  window.location.hash = "";
  mockQueue.mockResolvedValue(sampleQueue);
  mockClaim.mockResolvedValue(sampleDetail);
  mockActivity.mockResolvedValue(sampleActivity);
  mockHandlers.mockResolvedValue(sampleHandlers);
  mockInstructions.mockResolvedValue("# The UnderCover Agent");
});

afterEach(() => {
  cleanup();
  window.location.hash = "";
});

it("shows the queue at the root", async () => {
  render(<App />);
  expect(
    await screen.findByRole("heading", { name: "Claims queue" }),
  ).toBeDefined();
  expect(await screen.findAllByTestId("claim-row")).toHaveLength(3);
  const link = screen.getByRole("link", { name: "CLM-1001" });
  expect(link.getAttribute("href")).toBe("#/claims/CLM-1001");
});

it("shows the agent's instructions", async () => {
  window.location.hash = "#/instructions";
  render(<App />);
  expect(
    await screen.findByRole("heading", { name: "Agent instructions" }),
  ).toBeDefined();
  expect(screen.getByText("Read only")).toBeDefined();
  expect(await screen.findByText("# The UnderCover Agent")).toBeDefined();
});

it("shows one claim", async () => {
  window.location.hash = "#/claims/CLM-1001";
  render(<App />);
  expect(
    await screen.findByRole("heading", { name: "CLM-1001" }),
  ).toBeDefined();
  expect(screen.getByText(/My flight home from Rome/)).toBeDefined();
});
