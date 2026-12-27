# Decisions

Decisions taken in each phase. Unless stated otherwise, Claude proposed them and wrote the reasons, and the author accepted them.

## Phase 0

| Decision | Reason |
|---|---|
| Work outside OneDrive | Syncing can lock or damage the files used by Git and the dependencies. |
| Public repository, published with GitHub Pages | Free GitHub Pages requires it, and the project is meant to be seen. |
| Python 3.14 and numpy 2.4.6 | They match Pyodide 314.0.8, so results are identical on a computer and in the browser. |
| Pyodide loaded from the jsDelivr CDN | The site stays small. The cost is that it depends on that service. |
| Claude builds the hand-built case, not the author | It moves the project forward faster. The cost is a less independent check: a misreading could appear in both the workbook and the engine. |
| Help at every step of the app | Requested by the author, so that someone new to CLOs can follow what is happening. |

## Phase 1

| Decision | Reason |
|---|---|
| The module for coverage tests is `coverage`, not `tests` | `engine/tests` would be easily confused with the automated tests in `tests/`. |
| Amounts are floating-point euros, never rounded | It keeps the engine simple. Results match the workbook to the cent, and Python and Pyodide give identical digits. |
| Each payment stores a rule key, and the wording lives once in `engine/rules.py` | The "Why?" panel and the in-app help use the same text. |
| Quarter events are an input of the engine | Phase 1 can be tested with known events. Phase 3 will generate them at random. |
| The tests were checked with 15 deliberate errors | The first version missed 5 of them, so tests were added until all 15 were caught. |

## Phase 2

| Decision | Reason |
|---|---|
| The engine writes the sentences, formatted amounts and drawing proportions | The interface never calculates a financial value. |
| All three stories are calculated once, when the page opens | Moving between quarters is immediate, and going back needs no recalculation. |
| Yellow is used only for money | The eye follows the cash without a legend. |
| Tests recalculate every formula shown in the "Why?" panel | An explanation cannot disagree with the value it explains. |
| The tour uses real moments of one story | Its figures cannot drift away from the simulation. |
| Simple by default, with a "Show the details" switch | The first outside viewer liked the cascade but found the page hard for a beginner. Ratios, periods and the comparison are one click away for professionals. |
| Ratios are told as "for every €100 owed" | It needs no knowledge of coverage ratios, and the exact percentages stay in the details. |
| A small person stands by each level, and the 80 borrowers are drawn at the top | They show who is paid, who is not and who stopped paying. The engine decides their mood, so they never contradict the figures. |
| Nothing moves while the story is paused | It is easier to read, and respects people who avoid motion. |

## Phase 3

| Decision | Reason |
|---|---|
| The fate of every borrower is fixed at the start, from the seed | The player and the automatic manager face the same events, and a decision cannot change anyone else's luck. |
| Random numbers come from Python's own library, not numpy | The page starts faster, and results are identical in the browser. |
| Claude wrote the delayed compensation rule, from public sources | The specification left it to the author, who delegated it. The author can review the worked example. |
| The scenarios were calibrated by playing 250 games each with 8 simple strategies | Reinvesting wins in normal times and defending wins in a crisis. No simple strategy was the best in more than 40% of the games. |
| The page keeps only the seed and the decisions, and the engine replays the game | One copy of the rules, and a shared link will be able to show the same game. |
| Loans on offer grew from EUR 5m to 7.5m after a full game was played | About three loans are repaid each quarter. With three trades of EUR 5m, any sale left cash idle, so buying three was almost always best. |
| The first quarter plays at reading speed and the others three times faster | A full game should take about 10 minutes. |
| The preview shows the losses to expect | Without it, selling a fragile loan looked worse on every line. |
| Colours were added, each with one meaning: yellow is money, green is good, red is danger | The grey version felt heavy to beginners. Words always repeat the colour, for those who cannot tell colours apart. |
| News became headlines about each company, instead of "Bad rumours" | A concrete event is easier to understand and remember. The help says how often news is right. |
| The automatic manager was chosen by playing 250 games per scenario | It was the best of 9 strategies in 31%, 30% and 20% of the games, so it is a fair opponent that can be beaten. |
| Decisions are measured by replaying the game without each one | It is the only honest answer to "what did this cost me?", because the events stay the same. |
| The report also shows the best decision | A report with only the worst mistake discourages beginners. |
| The game lives in the address of the page | It can be shared without a server or accounts, and reloading does not lose the game. The engine checks everything in it, because anyone can edit a link. |
| An isometric look will be tested in one scene after the game works | The game changes the screen, so a scene built earlier would have to be redone. |
| The isometric cascade replaced the flat one, after a trial with both side by side | The author preferred it: water running down steps shows at once who is paid first. No library was needed. The flat drawing stays one click away, for those who find it easier to read. |
| A page explains who invests in CLOs, with its sources and the date they were checked | The first outside viewer asked how to invest. The page answers in general terms, names no products and recommends none. It must be checked again when the reform of Regulation (EU) 2017/2402 is in force. |
| A professional view was added to the game, and the simple one stays the default | The game hid most of what the engine knows. A credit professional expects test names, cushions and limits; a beginner does not. Both views read the same figures from the engine. |
| Four portfolio quality tests now limit purchases, in both views | They are what a manager watches every day, and they create the classic dilemma: more margin or better quality. The scale and the limits are ours and illustrative. |
| The limits were calibrated with 250 games per scenario and 9 strategies | Each limit refuses some purchases, and no strategy was the best in more than 32% of the games. |
| Links of the first version no longer open | The new rules would make old games play out differently, so they show a clear message instead of a wrong result. |
| A check repaired exactly to its minimum now shows as open | The engine already treated it as passed, but the screen said "Gate closed". The new tests compare the two views and found it. |
| Three short decisions were added to the first screen of the game | A full game takes about 10 minutes. Someone with two minutes can still face a real dilemma of a manager and learn its market name. |
| Each decision shows 1,000 possible futures instead of one | One outcome teaches the wrong lesson. A good decision can go badly, and a poor one can go well. |
| The situations were chosen so that each choice wins in at least a quarter of the futures | With an obvious answer there is nothing to weigh. A test keeps this true. |
| The results are calculated offline and saved in a file | 6,000 games are too slow for a browser. Tests repeat part of them and compare every text, so the file cannot go out of date unnoticed. |
| A small study measures what slow deliveries cost the owners | Few public tools model settlement. It gives the project one question of its own, with an answer anyone can repeat with one command. |
| In the study, every loan arrives on the same day, instead of adding days to each usual delay | It is easier to explain, and it shows where the target date changes the cost of a day. |
| The study is linked from the first screen of the game and the third decision, not from the menu | It is for the curious. A beginner does not need it. |
| A second waterfall, written again from the specification, is compared with the engine in every test run | One author can repeat the same slip in the code and in the spreadsheet. Two versions that agree in thousands of quarters rule out slips, though not a shared misreading of a rule. |
| Text was cut on the investors page, the start of the game and the short decisions | The author found the app heavy to read. What remains is what a visitor needs at that moment; the rest is folded or gone. |
| The professional view can be chosen before starting, and lists what is simpler than in a real deal | A professional decides in the first minute whether the author knows the subject. Saying what is missing is part of the answer. |
| A trade checker replaces the planned stress test (Break It) | The author wanted something useful, not only educational. "May I do this trade?" is a question a CLO team asks every day, and the engine already had almost every answer. |
| The checker must give the same tests as the game for the same portfolio | They reach the figures by different routes. A test compares all 15 of them in three games. |
| Portfolios are read as CSV or pasted from Excel, not as .xlsx files | It needs no new dependency, and copying cells works from any spreadsheet. |
| The portfolio is not saved, not even in the browser | Someone may paste data that is not theirs to leave behind on a computer. |
| The app opens on three pictures: learn, play, check | Each visitor finds their own way in. The page on investors moved inside "Learn", to keep three choices. |
| The desk of the game became a town | Reading rows of figures felt like work. A cloud over a roof is seen at once. The list of loans is still there for those who prefer it. |
| Text on the desk fell from about 580 to 130 words, and to 260 in the professional view | What the picture already says is no longer written beside it. The figures and the reasons remain, one click away. |
