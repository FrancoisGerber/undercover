import { ClaimPage } from "./ClaimPage";
import { InstructionsPage } from "./InstructionsPage";
import { QueuePage } from "./QueuePage";
import { useHashRoute } from "./useHashRoute";

export function App() {
  const route = useHashRoute();

  return (
    <div className="app">
      <header className="masthead">
        <a className="wordmark" href="#/queue">
          UnderCover <span>Claims</span>
        </a>
        <nav aria-label="Main">
          <a
            href="#/queue"
            aria-current={route.page === "instructions" ? undefined : "page"}
          >
            Queue
          </a>
          <a
            href="#/instructions"
            aria-current={route.page === "instructions" ? "page" : undefined}
          >
            Agent instructions
          </a>
        </nav>
      </header>

      <main>
        {route.page === "queue" && <QueuePage />}
        {route.page === "claim" && <ClaimPage claimId={route.claimId} />}
        {route.page === "instructions" && <InstructionsPage />}
      </main>

      <footer>
        <span className="wordmark small">UnderCover</span> Travel Insurance. All
        amounts in US dollars.
      </footer>
    </div>
  );
}
