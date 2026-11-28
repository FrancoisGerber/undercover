import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { parseHash, routeHref, useHashRoute } from "./useHashRoute";

afterEach(() => {
  cleanup();
  window.location.hash = "";
});

it("reads the route from the hash", () => {
  expect(parseHash("")).toEqual({ page: "queue" });
  expect(parseHash("#/claims/CLM-1001")).toEqual({
    page: "claim",
    claimId: "CLM-1001",
  });
  expect(parseHash("#/claims/CLM%2D1001")).toEqual({
    page: "claim",
    claimId: "CLM-1001",
  });
  expect(parseHash("#/instructions")).toEqual({ page: "instructions" });
  expect(parseHash("#/anything")).toEqual({ page: "queue" });
});

it("builds a link for a route", () => {
  expect(routeHref({ page: "queue" })).toBe("#/queue");
  expect(routeHref({ page: "instructions" })).toBe("#/instructions");
  expect(routeHref({ page: "claim", claimId: "CLM 1001" })).toBe(
    "#/claims/CLM%201001",
  );
});

it("follows hash changes", () => {
  const { result } = renderHook(() => useHashRoute());
  expect(result.current).toEqual({ page: "queue" });

  act(() => {
    window.location.hash = "#/instructions";
    window.dispatchEvent(new Event("hashchange"));
  });
  expect(result.current).toEqual({ page: "instructions" });

  act(() => {
    window.location.hash = "#/claims/CLM-1001";
    window.dispatchEvent(new Event("hashchange"));
  });
  expect(result.current).toEqual({ page: "claim", claimId: "CLM-1001" });
});
