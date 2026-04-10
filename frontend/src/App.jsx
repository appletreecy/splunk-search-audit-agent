import AuditRunner from "./components/AuditRunner";
import "./App.css";

export default function App() {
  return (
    <div className="app-shell">
      <div className="container">
        <header className="hero">
          <h1>Splunk Saved Search Audit Agent</h1>
          <p>
            Trigger the LLM agent to analyze saved searches, detect risky
            changes, and rebuild safer correlation searches.
          </p>
        </header>

        <AuditRunner />
      </div>
    </div>
  );
}