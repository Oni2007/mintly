import { Link } from "react-router-dom";
import { useTitle } from "../hooks";

export default function NotFound() {
  useTitle("Page not found");
  return (
    <div className="notfound">
      <span className="level-numeral" aria-hidden="true">404</span>
      <h1>There is no page at this address</h1>
      <p className="lead" style={{ margin: "0 auto 22px" }}>
        The link may be old, or the address may have a typing mistake.
      </p>
      <div className="button-row" style={{ justifyContent: "center" }}>
        <Link to="/" className="btn btn-primary">
          Go to dashboard
        </Link>
        <Link to="/learn" className="btn btn-secondary">
          See all lessons
        </Link>
      </div>
    </div>
  );
}
