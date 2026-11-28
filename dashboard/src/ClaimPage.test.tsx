import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { api, type ClaimDetail } from "./api";
import { ClaimPage } from "./ClaimPage";
import {
  sampleActivity,
  sampleDecision,
  sampleDetail,
  sampleHandlers,
} from "./sample";

vi.mock("./api", () => ({
  api: {
    claim: vi.fn(),
    activity: vi.fn(),
    handlers: vi.fn(),
    signOff: vi.fn(),
  },
}));

const mockClaim = vi.mocked(api.claim);
const mockActivity = vi.mocked(api.activity);
const mockHandlers = vi.mocked(api.handlers);
const mockSignOff = vi.mocked(api.signOff);

const awaiting: ClaimDetail = {
  ...sampleDetail,
  claim: { ...sampleDetail.claim, status: "awaiting_sign_off" },
  decision: { ...sampleDecision, payout: 1100, paid_at: null },
};

const signed: ClaimDetail = {
  ...awaiting,
  claim: { ...awaiting.claim, status: "decided" },
  decision: {
    ...sampleDecision,
    payout: 1100,
    handler: sampleHandlers[0],
    signed_off_at: "2026-07-01T11:00:00+00:00",
    paid_at: "2026-07-01T11:00:00+00:00",
  },
};

beforeEach(() => {
  vi.clearAllMocks();
  mockClaim.mockResolvedValue(sampleDetail);
  mockActivity.mockResolvedValue(sampleActivity);
  mockHandlers.mockResolvedValue(sampleHandlers);
});

afterEach(cleanup);

it("shows the claim, its decision and its steps", async () => {
  render(<ClaimPage claimId="CLM-1001" />);
  expect(
    await screen.findByRole("heading", { name: "CLM-1001" }),
  ).toBeDefined();
  expect(screen.getByText(/My flight home from Rome/)).toBeDefined();
  expect(screen.getByText("Meridian Air cancellation notice")).toBeDefined();
  expect(screen.getByText("Approved")).toBeDefined();
  expect(screen.getAllByText("$420.00").length).toBeGreaterThan(0);
  expect(screen.getByText("Section 3: Trip Delay")).toBeDefined();
  expect(screen.getByText("UnderCover Premium for Maya Patel")).toBeDefined();
  expect(screen.getByText(/Checked bag arrived 30 hours late/)).toBeDefined();
  expect(screen.getByText("Reading the policy wording")).toBeDefined();
  expect(screen.getByText("In progress")).toBeDefined();
});

it("says when the agent has not decided yet", async () => {
  mockClaim.mockResolvedValue({ ...sampleDetail, decision: null });
  render(<ClaimPage claimId="CLM-1001" />);
  expect(
    await screen.findByText(/has not decided this claim yet/),
  ).toBeDefined();
});

it("asks for a second confirmation and signs off", async () => {
  mockClaim.mockResolvedValue(awaiting);
  mockSignOff.mockResolvedValue(signed);
  render(<ClaimPage claimId="CLM-1001" />);

  expect(
    await screen.findByText(/Payment of \$1,100\.00 is blocked/),
  ).toBeDefined();
  fireEvent.click(
    screen.getByRole("button", { name: "Sign off and record payment" }),
  );
  expect(
    screen.getByText(/Confirm \$1,100\.00 for Dana Whitfield/),
  ).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: "Confirm sign-off" }));

  expect(await screen.findByText("Signed off by")).toBeDefined();
  expect(mockSignOff).toHaveBeenCalledWith("CLM-1001", "HND-01");
  expect(screen.getByText("Decided")).toBeDefined();
});

it("lets the handler cancel", async () => {
  mockClaim.mockResolvedValue(awaiting);
  render(<ClaimPage claimId="CLM-1001" />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Sign off and record payment" }),
  );
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(
    screen.getByRole("button", { name: "Sign off and record payment" }),
  ).toBeDefined();
  expect(mockSignOff).not.toHaveBeenCalled();
});

it("shows an error when the sign-off fails", async () => {
  mockClaim.mockResolvedValue(awaiting);
  mockSignOff.mockRejectedValue(new Error("blocked"));
  render(<ClaimPage claimId="CLM-1001" />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Sign off and record payment" }),
  );
  fireEvent.click(screen.getByRole("button", { name: "Confirm sign-off" }));
  expect((await screen.findByRole("alert")).textContent).toBe("blocked");
});

it("shows an error when the claim cannot be loaded", async () => {
  mockClaim.mockRejectedValue(new Error("missing"));
  render(<ClaimPage claimId="CLM-9999" />);
  expect((await screen.findByRole("alert")).textContent).toBe("missing");
});
