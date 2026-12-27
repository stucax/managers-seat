// Plain-language help. The examples are illustrations, not values from the simulation.

export type Term = { name: string; what: string; why: string; example: string };

export const GLOSSARY = {
  clo: {
    name: "CLO",
    what: "Collateralised loan obligation: a company that borrows from investors and uses the money to buy many loans to companies.",
    why: "It lets investors choose how much risk they take on the same group of loans.",
    example: "A cautious investor buys Class A. One who wants more return, and accepts more risk, buys Class E.",
  },
  class: {
    name: "Class",
    what: "A group of investors with the same place in the queue. Class A is first, Class E is last.",
    why: "The place in the queue decides who is paid first and who loses first.",
    example: "If there is only enough cash for A and B, then C, D and E have to wait.",
  },
  owners: {
    name: "Owners",
    what: "The investors in the last layer, also called the equity or subordinated notes. They have no fixed interest.",
    why: "They take the first losses, and in return they keep all that is left when things go well.",
    example: "In a good year they can earn far more than Class A. In a bad one, nothing.",
  },
  interest: {
    name: "Interest",
    what: "What borrowers pay every quarter for using the money.",
    why: "It is the income that pays everyone in the deal.",
    example: "A loan of €100 at 5% a year brings in about €1.25 each quarter.",
  },
  principal: {
    name: "Loan money, or principal",
    what: "The amount lent, not the interest on it. It comes back when a loan is repaid, sold or partly recovered.",
    why: "It follows its own route, because it is the investors' capital and not income.",
    example: "A company repays its €5m loan early: that €5m is loan money, not interest.",
  },
  Reinvestment: {
    name: "Reinvestment period",
    what: "The first years of the deal, when the manager may use repaid loans to buy new ones.",
    why: "It keeps the deal working at full size for longer.",
    example: "A loan is repaid in year one, and the cash buys another loan instead of repaying Class A.",
  },
  Repayment: {
    name: "Repayment period",
    what: "The final phase, also called amortisation. Repaid loans now repay the investors, starting with Class A.",
    why: "The deal shrinks, and the safest investors get their money back first.",
    example: "Six loans are repaid, and all of that cash goes to Class A.",
  },
  Closing: {
    name: "Closing",
    what: "The last quarter. The remaining loans are sold and the cash is paid out in order.",
    why: "It shows who got all their money back and who did not.",
    example: "If the sale brings in less than the debt, the lowest classes lose first.",
  },
  oc: {
    name: "OC ratio",
    what: "Overcollateralisation: the value of the loans divided by the debt.",
    why: "It shows how much the loans can lose before the investors in that class are at risk.",
    example: "Loans worth €120 against €100 of debt give a ratio of 120%.",
  },
  ic: {
    name: "IC ratio",
    what: "Interest coverage: the interest coming in divided by the interest due.",
    why: "Loans can be worth enough and still not pay enough. This test catches that.",
    example: "€12 coming in against €10 due gives a ratio of 120%.",
  },
  trigger: {
    name: "Minimum, or trigger",
    what: "The lowest ratio allowed. Below it, the gate closes.",
    why: "It makes the deal protect the safest investors early, without waiting for anyone to decide.",
    example: "With a minimum of 106%, a ratio of 105.4% closes the gate.",
  },
  euribor: {
    name: "Euribor",
    what: "A reference interest rate for the euro. Loans and classes pay Euribor plus a fixed margin.",
    why: "When it moves, the income from the loans and the cost of the debt move together.",
    example: "Euribor of 2% plus a margin of 3.75% gives 5.75% a year.",
  },
  margin: {
    name: "Margin",
    what: "The fixed part of an interest rate, on top of Euribor. Also called the spread.",
    why: "The deal lives on the difference between the margin it earns and the margin it pays.",
    example: "Loans earn 3.75% over Euribor, while Class A costs 1.30%.",
  },
  default: {
    name: "Default",
    what: "A borrower stops paying.",
    why: "The interest stops, and only part of the loan is usually recovered, some time later.",
    example: "A €5m loan defaults, and a year later €3.25m is recovered.",
  },
  ccc: {
    name: "CCC loans",
    what: "Loans to companies judged very likely to run into trouble.",
    why: "A deal may hold only a few. Above the limit, they count at their lower market price.",
    example: "With a limit of 7.5%, the part above it counts at 75 instead of 100.",
  },
} satisfies Record<string, Term>;

export type TermId = keyof typeof GLOSSARY;

// Which rows of the "Why?" panel need a help mark.
export const TERM_IN_LABEL: [RegExp, TermId][] = [
  [/CCC/, "ccc"],
  [/trigger/, "trigger"],
  [/margin/i, "margin"],
  [/Euribor/, "euribor"],
  [/OC test|OC ratio/, "oc"],
  [/IC test/, "ic"],
  [/stopped paying/, "default"],
  [/this class/, "class"],
];
