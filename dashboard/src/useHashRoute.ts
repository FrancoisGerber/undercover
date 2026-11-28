import { useEffect, useState } from "react";

export type Route =
  | { page: "queue" }
  | { page: "claim"; claimId: string }
  | { page: "instructions" };

export function parseHash(hash: string): Route {
  const path = hash.replace(/^#/, "");
  if (path === "/instructions") {
    return { page: "instructions" };
  }
  const match = /^\/claims\/([^/]+)$/.exec(path);
  if (match) {
    return { page: "claim", claimId: decodeURIComponent(match[1]) };
  }
  return { page: "queue" };
}

export function routeHref(route: Route): string {
  switch (route.page) {
    case "claim":
      return `#/claims/${encodeURIComponent(route.claimId)}`;
    case "instructions":
      return "#/instructions";
    default:
      return "#/queue";
  }
}

export function useHashRoute(): Route {
  const [route, setRoute] = useState<Route>(() =>
    parseHash(window.location.hash),
  );

  useEffect(() => {
    const onChange = () => {
      setRoute(parseHash(window.location.hash));
    };
    window.addEventListener("hashchange", onChange);
    return () => {
      window.removeEventListener("hashchange", onChange);
    };
  }, []);

  return route;
}
