// If a page crashes while rendering, show a way back instead of a blank screen.

import { Component, ReactNode } from "react";

interface State {
  failed: boolean;
}

export default class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { failed: false };

  static getDerivedStateFromError(): State {
    return { failed: true };
  }

  componentDidCatch(error: unknown) {
    console.error("Mintly page error:", error);
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className="notfound">
        <h1>This page hit a problem</h1>
        <p className="lead" style={{ margin: "0 auto 20px" }}>
          Your data is safe. Reload the page, or go back to the dashboard.
        </p>
        <a className="btn btn-primary" href="/">
          Go to dashboard
        </a>
      </div>
    );
  }
}
