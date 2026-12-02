// Expense category colours. Each one is taken from an Indian banknote, so the
// chart and the ledger share a palette that belongs to the subject.
// The values mirror the --cat-* variables in styles.css.

export const CATEGORY_COLOURS: Record<string, string> = {
  Food: "#e08a1e", //            ₹200 note, orange
  Travel: "#2b9fc4", //          ₹50 note, blue
  Rent: "#7d8a86", //            ₹500 note, stone grey
  "Phone/Internet": "#9b8ac4", // ₹100 note, lavender
  Study: "#1f9e75", //           brand green
  Fun: "#c2468a", //             ₹2000 note, magenta
  Other: "#8a5a3c", //           ₹10 note, chocolate brown
};

export const categoryColour = (category: string) => CATEGORY_COLOURS[category] ?? "#7d8a86";
