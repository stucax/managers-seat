import { Person } from "./Figures";

// General information, checked against the sources at the end of the page. No products and no recommendations.

const LAYERS = [
  {
    id: "A",
    name: "Class A",
    risk: "First to be paid, lowest return",
    who: "Banks and asset managers, with about four tenths each. Insurers, pension funds and hedge funds buy the rest.",
    why: "They have large sums to place and want little risk. For them, a small extra return on a very safe class is enough.",
  },
  {
    id: "C",
    name: "Classes B to D",
    risk: "The middle of the queue",
    who: "Mostly asset managers, who invest other people's money. Insurers and banks also buy the safer ones.",
    why: "It pays more than Class A, and the layers below still take the first losses.",
  },
  {
    id: "E",
    name: "Class E",
    risk: "Last of the lenders",
    who: "Asset managers and hedge funds. Banks and insurers almost disappear here.",
    why: "It pays the highest interest, to investors who can live with a loss.",
  },
  {
    id: "equity",
    name: "Owners",
    risk: "Paid last, no fixed return",
    who: "Hedge funds, asset managers and the CLO managers themselves, with about a third each.",
    why: "They look for a high return and accept losing it all. A manager who invests here also shares the pain of a bad decision.",
  },
];

const SOURCES = [
  {
    href: "https://www.ecb.europa.eu/pub/financial-stability/fsr/focus/2019/pdf/ecb~a6da925d87.fsrbox201905_04.pdf",
    name: "European Central Bank, Financial Stability Review, May 2019",
    what: "Who buys each class of new European CLOs. The shares above are rounded readings of its chart.",
  },
  {
    href: "https://www.esma.europa.eu/sites/default/files/trv_2019_2-leveraged_loans_clos_trends_and_risks.pdf",
    name: "ESMA, the European markets regulator, 2019",
    what: "Banks, insurers and pension funds choose the safest classes, and other funds the riskier ones.",
  },
  {
    href: "https://www.fsb.org/uploads/P191219.pdf",
    name: "Financial Stability Board, December 2019",
    what: "Who is exposed to CLOs around the world, and how much is still unknown.",
  },
  {
    href: "https://eur-lex.europa.eu/eli/reg/2017/2402/oj/eng",
    name: "Regulation (EU) 2017/2402, articles 3, 5 and 6",
    what: "Sales to ordinary people, checks by professional investors, and the 5% rule.",
  },
  {
    href: "https://www.arthurcox.com/knowledge/eu-securitisation-reforms-what-made-the-cut/",
    name: "Arthur Cox, a law firm, December 2026",
    what: "The state of the reform of that law.",
  },
  {
    href: "https://www.9fin.com/insights/clo-ucits-etfs",
    name: "9fin, trade press, October 2025",
    what: "Funds that hold CLOs, and what regulators were reported to think of them.",
  },
];

export function Investors({ onLearn }: { onLearn: () => void }) {
  return (
    <main className="investors">
      <header>
        <h2>Who invests in CLOs?</h2>
        <p className="lead">
          Almost only professionals. Each one picks a place in the queue: the safe classes at the top, or the riskier
          ones at the bottom.
        </p>
      </header>

      <section aria-label="Who buys each class">
        <h3>Who buys each class</h3>
        <ul className="layers">
          {LAYERS.map((layer) => (
            <li key={layer.id} className={`layer who-${layer.id}`}>
              <svg viewBox="-20 -48 40 50" aria-hidden="true">
                <Person id={layer.id} x={0} y={0} mood="waiting" active={false} />
              </svg>
              <div>
                <h4>
                  {layer.name} <span>{layer.risk}</span>
                </h4>
                <p>{layer.who}</p>
                <p className="key">{layer.why}</p>
              </div>
            </li>
          ))}
        </ul>
        <p className="key">
          The shares are for new European CLOs and come from a 2019 study by the European Central Bank, so today's may
          differ. The reasons are a simple explanation, not a survey.
        </p>
      </section>

      <section aria-label="Ordinary people">
        <h3>Can ordinary people invest in one?</h3>
        <p>In the European Union it is possible by law, but only under strict conditions, and it is rare.</p>
        <ul className="points">
          <li>
            <strong>Buying a class directly.</strong> The seller must first test whether it suits the buyer, and say no if it
            does not. For anyone with up to €500,000 in savings and investments, at least €10,000 must go in at the start,
            and all such investments together may not pass 10% of the total.
          </li>
          <li>
            <strong>Through a fund.</strong> Some European funds hold the safest classes. In October 2025, the trade press
            reported that the regulators in Ireland and Luxembourg wanted them kept for professionals. We found no official
            text that confirms it.
          </li>
          <li>
            <strong>Without knowing.</strong> Insurers and pension funds buy CLOs, so some people have a small exposure
            through a policy or a pension.
          </li>
        </ul>
      </section>

      <section aria-label="Rules">
        <h3>Two rules that protect investors</h3>
        <ul className="points">
          <li>
            <strong>Someone behind the deal must share the risk.</strong> The law makes them keep at least 5% of it, so they
            lose too if it goes wrong.
          </li>
          <li>
            <strong>Professional investors must do their homework.</strong> They have to check the deal before buying, and
            keep watching it afterwards.
          </li>
        </ul>
      </section>

      <section aria-label="What can go wrong">
        <h3>What can go wrong</h3>
        <ul className="points">
          <li>
            <strong>Companies stop paying.</strong> The owners lose first, then Class E, and so on up.
          </li>
          <li>
            <strong>The price falls.</strong> Even a class that ends up fully repaid can be worth less if it is sold in a bad
            moment.
          </li>
          <li>
            <strong>It may be hard to sell.</strong> There are few buyers, and fewer still when everyone is worried.
          </li>
          <li>
            <strong>It is hard to judge.</strong> The result depends on many loans, on the rules and on the manager.
          </li>
        </ul>
        <div className="controls">
          <button type="button" className="primary" onClick={onLearn}>
            See how the losses move up
          </button>
        </div>
      </section>

      <section aria-label="Sources" className="sources">
        <h3>Sources</h3>
        <ul>
          {SOURCES.map((source) => (
            <li key={source.href}>
              <a href={source.href} target="_blank" rel="noreferrer">
                {source.name}
              </a>
              . {source.what}
            </li>
          ))}
        </ul>
        <p className="today">
          <strong>General information, checked in December 2026. It is not advice.</strong> A reform of the European law has
          been agreed but was not yet in force. Other countries have other rules. This page names no products and
          recommends none.
        </p>
      </section>
    </main>
  );
}
