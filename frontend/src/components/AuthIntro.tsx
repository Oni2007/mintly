// The left side of the sign-in and sign-up pages: one line about what this is,
// then what is inside, set as passbook rows.

const CONTENTS = [
  ["Level 1, Money basics", "5 lessons"],
  ["Level 2, Money management", "5 lessons"],
  ["Level 3, Growing money", "6 lessons"],
  ["AI tutor", "answers with sources"],
  ["Expense tracker", "in rupees"],
];

export default function AuthIntro({ heading, text }: { heading: string; text: string }) {
  return (
    <div className="auth-intro">
      <h1>{heading}</h1>
      <p>{text}</p>
      <dl className="contents">
        {CONTENTS.map(([name, detail]) => (
          <div key={name} className="passbook-row">
            <dt>{name}</dt>
            <span className="leader" aria-hidden="true" />
            <dd>{detail}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
