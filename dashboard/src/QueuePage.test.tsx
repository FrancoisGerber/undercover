import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { api } from "./api";
import { QueuePage } from "./QueuePage";
import { sampleQueue } from "./sample";

vi.mock("./api", () => ({
  api: { queue: vi.fn() },
}));

const mockQueue = vi.mocked(api.queue);

beforeEach(() => {
  vi.clearAllMocks();
  mockQueue.mockResolvedValue(sampleQueue);
});

afterEach(cleanup);

it("lists the queue with its statuses", async () => {
  render(<QueuePage />);
  expect(await screen.findAllByTestId("claim-row")).toHaveLength(3);
  const rows = screen.getAllByTestId("claim-row");
  expect(within(rows[0]).getByText("Waiting")).toBeDefined();
  expect(within(rows[1]).getByText("Waiting for sign-off")).toBeDefined();
  expect(screen.getByText("$1,150.00")).toBeDefined();
  expect(screen.getByText("Tom Becker")).toBeDefined();
});

it("filters without another request", async () => {
  render(<QueuePage />);
  await screen.findAllByTestId("claim-row");
  fireEvent.click(screen.getByRole("button", { name: /In progress/ }));
  expect(screen.queryAllByTestId("claim-row")).toHaveLength(0);
  expect(screen.getByText("No claims with this status.")).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: /Decided/ }));
  expect(screen.getAllByTestId("claim-row")).toHaveLength(1);
  expect(mockQueue).toHaveBeenCalledTimes(1);
});

it("shows an error when the backend fails", async () => {
  mockQueue.mockRejectedValue(new Error("offline"));
  render(<QueuePage />);
  expect((await screen.findByRole("alert")).textContent).toBe("offline");
});
