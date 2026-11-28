import { useEffect, useState } from "react";
import { api } from "./api";
import { errorMessage } from "./format";

export function InstructionsPage() {
  const [text, setText] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void api
      .instructions()
      .then((value) => {
        if (active) setText(value);
      })
      .catch((reason: unknown) => {
        if (active) setError(errorMessage(reason));
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <section>
      <div className="page-heading">
        <div>
          <h1>Agent instructions</h1>
          <p className="lede">
            What the UnderCover Agent is told for every claim. The claims team
            reads it here; the agent fetches the same text from the backend.
          </p>
        </div>
        <span className="read-only">Read only</span>
      </div>

      {error !== null && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {error === null && text === null && (
        <p className="empty">Loading the instructions...</p>
      )}
      {text !== null && <pre className="panel instructions">{text}</pre>}
    </section>
  );
}
