import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { api } from "./api";
import { InstructionsPage } from "./InstructionsPage";

vi.mock("./api", () => ({
  api: { instructions: vi.fn() },
}));

const mockInstructions = vi.mocked(api.instructions);

beforeEach(() => {
  vi.clearAllMocks();
  mockInstructions.mockResolvedValue("# The UnderCover Agent");
});

afterEach(cleanup);

it("shows the instructions as read-only text", async () => {
  render(<InstructionsPage />);
  expect(await screen.findByText("# The UnderCover Agent")).toBeDefined();
  expect(screen.getByText("Read only")).toBeDefined();
  expect(
    screen.getByRole("heading", { name: "Agent instructions" }),
  ).toBeDefined();
});

it("shows an error when the instructions cannot be loaded", async () => {
  mockInstructions.mockRejectedValue(new Error("offline"));
  render(<InstructionsPage />);
  expect((await screen.findByRole("alert")).textContent).toBe("offline");
});
