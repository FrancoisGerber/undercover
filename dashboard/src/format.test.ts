import { describe, expect, it } from "vitest";
import {
  date,
  errorMessage,
  humanize,
  money,
  OUTCOME_LABELS,
  STATUS_LABELS,
  time,
} from "./format";

describe("format", () => {
  it("shows dollars with two decimals", () => {
    expect(money(1250)).toBe("$1,250.00");
    expect(money(420.5)).toBe("$420.50");
    expect(money(null)).toBe("$0.00");
  });

  it("shows dates without shifting the day", () => {
    expect(date("2026-06-18")).toBe("Jun 18, 2026");
    expect(date("2026-12-01")).toBe("Dec 1, 2026");
  });

  it("shows a time", () => {
    expect(time("2026-07-01T10:30:00")).toBe("10:30 AM");
  });

  it("turns field names into labels", () => {
    expect(humanize("trip_delay")).toBe("Trip delay");
    expect(humanize("awaiting_sign_off")).toBe("Awaiting sign off");
    expect(STATUS_LABELS.decided).toBe("Decided");
    expect(OUTCOME_LABELS.refer).toBe("Referred");
  });

  it("describes errors", () => {
    expect(errorMessage(new Error("offline"))).toBe("offline");
    expect(errorMessage("nope")).toBe("Something went wrong");
  });
});
