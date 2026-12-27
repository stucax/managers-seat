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
    what: "Interest coverage: the interest coming in, after the running costs, divided by the interest due.",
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
  loan: {
    name: "A loan in your fund",
    what: "Money that a company owes to your fund. You are its lender: you do not own the company or its shares. Large loans are split among many lenders, and you hold a slice.",
    why: "The slice pays you interest every quarter, and the full amount at the end. If the company stops paying, the loss is yours.",
    example: "A company borrowed €300m from banks and funds. Your fund holds €5m of it, and earns about €75k a quarter at 6%.",
  },
  sell: {
    name: "Selling a loan",
    what: "Another investor pays you today and takes your place as the lender. The company still owes the same amount, but to someone else.",
    why: "You leave before a possible problem. In return, you give up the interest and often accept a small loss.",
    example: "You sell a €5m slice at €96 and get €4.8m. You lose €200k for certain, but if the company fails later, it is not your problem.",
  },
  buy: {
    name: "Buying a loan",
    what: "You pay the bank or fund that holds the slice, and become the lender in its place. The company already has its money, so nothing goes to it.",
    why: "It puts your cash to work: cash earns nothing, while a loan pays interest. You also take the risk that the company stops paying.",
    example: "You pay €4.8m for a €5m slice at €96. It pays interest on €5m, and if the company repays it all, you also gain €200k.",
  },
  safety: {
    name: "Safety margin",
    what: "How much value the loans can lose before a safety check fails and a gate closes.",
    why: "When a gate closes, cash that was going to the owners and the last classes repays Class A instead.",
    example: "With a margin of €10m, two lost loans of €5m would use it up if nothing were recovered.",
  },
  value: {
    name: "What the owners have",
    what: "The cash the owners have already received, plus what they would get if every loan were sold today and all the lenders repaid.",
    why: "This is your score. The game ends well for the owners if it finishes above what they invested.",
    example: "They received €12m and a sale today would leave €28m: they have €40m, against €38m invested.",
  },
  cash: {
    name: "Cash to invest",
    what: "Money from loans that were repaid or sold, waiting to buy new loans.",
    why: "It earns nothing while it waits, but the interest owed to the lenders keeps running.",
    example: "€5m lent at 6% earns about €75k a quarter. As cash, it earns nothing.",
  },
  risk: {
    name: "Risk",
    what: "How likely a company is to stop paying, from 1 dot (low) to 5 dots (very high). It comes from its rating, such as BB or B-.",
    why: "Riskier companies usually pay more interest. You choose how much danger that extra money is worth.",
    example: "In this game, a company with 5 dots is about 20 times more likely to stop paying in a quarter than one with 3.",
  },
  pays: {
    name: "What a loan pays",
    what: "The interest rate for a whole year: Euribor plus the margin agreed with the company.",
    why: "Interest is what pays the lenders, and then the owners.",
    example: "A €5m loan at 6% brings in about €75k every quarter.",
  },
  price: {
    name: "Price",
    what: "What a loan costs today for every €100 that the company owes.",
    why: "A low price means buyers are worried. You may be getting a bargain, or a loan about to fail.",
    example: "At €96, you pay €4.8m for a €5m loan. If the company repays it all, you gain €200k.",
  },
  news: {
    name: "News",
    what: "Headlines about one company. They hint at the coming quarter, but they do not tell you for sure.",
    why: "Selling at every bad headline is expensive. Ignoring them all is dangerous. Look at the risk as well.",
    example: "Bad news about a company with 1 dot is rarely serious. With 5 dots, it deserves attention.",
  },
  rules: {
    name: "Rules for what you buy",
    what: "Four limits on your loans as a whole: how risky they are, how much they pay, how long they last and how spread out they are.",
    why: "The investors lent money for a certain kind of portfolio. The rules stop the manager from quietly turning it into another one.",
    example: "Your average risk is already above the limit. You may still buy, but only a loan that brings the average down.",
  },
  life: {
    name: "Life",
    what: "The years left until the company must repay the loan. Many repay earlier.",
    why: "A long loan pays interest for longer, but it is also exposed to trouble for longer, and its price moves more.",
    example: "Two loans of the same size, with 3 and 5 years left, have an average life of 4 years.",
  },
  losses: {
    name: "Losses to expect",
    what: "What loans like yours lose in an average year, judging only by their risk.",
    why: "It lets you compare the extra interest of a risky loan with the money it may lose.",
    example: "A change from €2.0m to €1.9m means your loans became a little safer.",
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
