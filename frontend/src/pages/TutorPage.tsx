// The tutor on its own page (the same chat also sits beside every lesson).
// The starter questions follow the levels the student has unlocked.

import { useAuth } from "../auth";
import TutorChat from "../components/TutorChat";
import { useTitle } from "../hooks";

const STARTERS: Record<number, string[]> = {
  1: ["What is an emergency fund?", "How does the 50/30/20 rule work?", "Do I need a PIN to receive money on UPI?"],
  2: ["What is a credit score?", "What is the difference between a flat rate and a reducing balance?"],
  3: ["What is a SIP?", "How do I check if an adviser is registered with SEBI?"],
};

export default function TutorPage() {
  useTitle("AI tutor");
  const { user } = useAuth();
  const level = user?.current_level ?? 1;

  // Newest level first, then earlier ones, four at most.
  const suggestions = [3, 2, 1]
    .filter((n) => n <= level)
    .flatMap((n) => STARTERS[n])
    .slice(0, 4);

  return (
    <div className="page page-narrow">
      <div>
        <h1>AI tutor</h1>
        <p className="lead">
          Ask about anything in the lessons you have unlocked. Every answer comes from the lessons and names its source.
          The tutor does not give investment advice.
        </p>
      </div>
      <div className="panel">
        <TutorChat suggestions={suggestions} />
      </div>
    </div>
  );
}
