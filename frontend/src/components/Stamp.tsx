// The rubber stamp: Mintly's mark for anything finished (a lesson, a quiz, a
// level). `fresh` plays the landing animation once, for a stamp earned just now.

interface Props {
  children: string;
  tone?: "green" | "amber" | "muted";
  large?: boolean;
  fresh?: boolean;
  testId?: string;
}

export default function Stamp({ children, tone = "green", large, fresh, testId }: Props) {
  const classes = ["stamp", tone !== "green" ? `stamp-${tone}` : "", large ? "stamp-large" : "", fresh ? "is-fresh" : ""];
  return (
    <span className={classes.filter(Boolean).join(" ")} data-testid={testId}>
      {children}
    </span>
  );
}
