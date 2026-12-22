"""Quick lessons for Unit 4. In each question the first option is the right one; the page shuffles them.

("q", question, [right, wrong, ...], why)   or   ("n", question, number, unit, why)
"""
LESSONS = [
 ("portfolio", "What is a portfolio?", [
   "Your mother keeps some money in a fixed deposit, some in gold and some in a mutual fund. Together, these are her **portfolio**: all the investments a person holds.",
   "**Portfolio management** means choosing that mix, watching it and changing it, so that the return is worth the risk for that particular person."],
  [("q", "Which of these is a portfolio?", ["An FD, some gold and shares of two companies", "Only the price of one share", "A bank's interest rate"], "A portfolio is the whole collection of investments held together."),
   ("q", "Portfolio management mainly tries to balance two things. Which two?", ["Risk and return", "Tax and salary", "Price and colour of the certificate"], "Every portfolio decision asks: is this return worth this risk?"),
   ("q", "A retired teacher and a 22-year-old should hold the same portfolio.", ["False", "True"], "They differ in goals, time and ability to bear loss, so the right mix differs too."),
   ("q", "Portfolio management ends once the investments are bought.", ["False", "True"], "It continues: watch the results and revise the mix when needed.")]),
 ("diversify", "Why diversify?", [
   "A trader sells only umbrellas. In a dry year he suffers. If he also sells ice cream, a dry year hurts one business but helps the other.",
   "**Diversification** means spreading money across investments that do not all move together. A loss in one can be softened by another.",
   "How closely two shares move together is measured by **correlation**, from -1 (exactly opposite) to +1 (exactly together). The lower it is, the more risk falls."],
  [("q", "Why does the trader add ice cream to umbrellas?", ["Because both do not suffer at the same time", "Because ice cream always makes a profit", "Because two shops cost less than one"], "It is not about more items, but items that behave differently."),
   ("q", "Which correlation reduces risk the most?", ["-1", "0", "+1"], "At -1 the two move in exactly opposite ways, so ups and downs can cancel."),
   ("q", "Two shares have correlation +1. What does combining them do to risk?", ["Only averages it, with no reduction", "Removes it fully", "Always doubles it"], "They rise and fall together, so nothing cancels."),
   ("q", "Which is better diversified?", ["A bank, a medicine and a cement company", "Three textile companies in Surat"], "Three textile firms face the same problems at the same time.")]),
 ("process", "The portfolio management process", [
   "Think of planning a family trip: decide the purpose and budget, study the options, choose, travel, then look back and learn.",
   "A portfolio follows similar steps: **1. Set objectives and limits. 2. Analyse securities. 3. Construct the portfolio. 4. Revise it. 5. Evaluate performance.** Books may name the steps a little differently."],
  [("q", "What comes first?", ["Setting the investor's objectives", "Buying shares", "Measuring performance"], "Without a goal, you cannot say which investment is suitable."),
   ("q", "Choosing which securities to hold, and how much of each, is called...", ["Portfolio construction", "Portfolio evaluation", "Listing"], "Construction decides both the selection and the weights."),
   ("q", "Shares have grown from 50% to 70% of the portfolio, so some are sold to return to 50%. Which step is this?", ["Portfolio revision", "Setting objectives", "Security analysis"], "Bringing the mix back to plan is revision, also called rebalancing."),
   ("q", "Comparing the portfolio's return and risk with a benchmark is...", ["Performance evaluation", "Security analysis", "Book building"], "Evaluation asks whether the result was good for the risk taken.")]),
 ("risk", "Two kinds of risk", [
   "A fire in one factory hurts one company. A rise in interest rates touches almost every company.",
   "The first is **unsystematic risk**: it belongs to one company or industry, and diversification can reduce it. The second is **systematic risk**, or market risk: diversification cannot remove it.",
   "**Beta** measures systematic risk. The market's beta is 1. A share with beta 1.5 tends to move about 1.5% when the market moves 1%."],
  [("q", "A strike at one company is an example of...", ["Unsystematic risk", "Systematic risk"], "It affects that company, not the whole market."),
   ("q", "Which risk remains even after holding many different shares?", ["Systematic risk", "Unsystematic risk", "No risk remains"], "Market-wide events touch all companies."),
   ("n", "A share has beta 1.5. The market rises 4%. By about how much would you expect the share to rise?", 6, "%", "1.5 x 4 = 6. Beta gives a tendency, not a promise."),
   ("q", "A share with beta 0.6 is...", ["Less sensitive than the market", "More sensitive than the market", "Free of all risk"], "Beta below 1 means smaller market-linked movements. Its own company risk still exists.")]),
 ("markowitz", "Markowitz: the smart mix", [
   "When you mix two shares, the return is a simple average, but the risk usually is not. That is Harry Markowitz's great idea.",
   "**Portfolio return** = (weight of A x return of A) + (weight of B x return of B). With 50% each in shares giving 10% and 20%, the return is 5 + 10 = 15%.",
   "**Portfolio risk** also depends on correlation. If it is below +1, risk is less than the weighted average of the two risks.",
   "A portfolio is **efficient** if no other gives more return for the same risk, or less risk for the same return. All such portfolios form the **efficient frontier**."],
  [("n", "60% is in A (return 15%) and 40% is in B (return 10%). What is the portfolio return?", 13, "%", "0.6 x 15 = 9 and 0.4 x 10 = 4. Total 13."),
   ("q", "Correlation is 0.3. Portfolio risk will be...", ["Less than the weighted average risk", "Equal to the weighted average risk", "More than the weighted average risk"], "Only at +1 does risk equal the weighted average."),
   ("n", "Two shares each have SD 10%, with 50% in each and correlation -1. What is the portfolio SD?", 0, "%", "The movements cancel exactly: 0.5 x 10 - 0.5 x 10 = 0. This is rare in real life."),
   ("q", "Portfolios P and Q have the same risk. P gives 14% and Q gives 11%. Which cannot be efficient?", ["Q", "P"], "P gives more for the same risk, so nobody sensible would choose Q."),
   ("q", "Common exam mistake: calculating portfolio SD as...", ["A simple weighted average of the two SDs", "The square root of the variance"], "You must include the covariance term, then take the square root.")]),
 ("capm", "CAPM: how much return is fair?", [
   "A friend offers you 6% with no risk. Would you take a risky deal for 6%? No. You would ask for something extra.",
   "**CAPM** says: return you need = safe return + extra reward for market risk.",
   "In symbols: **Required return = Rf + Beta x (Rm - Rf)**. Rf is the risk-free rate, Rm the market return, and (Rm - Rf) the market risk premium.",
   "Example: Rf 5%, Rm 11%, beta 1. Premium = 11 - 5 = 6. Required return = 5 + 1 x 6 = 11%."],
  [("n", "The risk-free rate is 6% and the market return is 12%. What is the market risk premium?", 6, "%", "Rm - Rf = 12 - 6 = 6."),
   ("n", "Rf 6%, Rm 12%, beta 1.5. What is the required return?", 15, "%", "6 + 1.5 x (12 - 6) = 6 + 9 = 15."),
   ("q", "Beta is 0. What does CAPM give as the required return?", ["The risk-free rate", "Zero", "The market return"], "With no market risk there is no extra reward, only Rf."),
   ("q", "The required return is 15%, but you expect the share to give 17%. In theory it is...", ["Underpriced", "Overpriced", "Fairly priced"], "It offers more than needed for its risk, so its price is low in theory. This is a classroom conclusion, not a tip."),
   ("q", "Common exam mistake: multiplying beta by...", ["Rm alone, forgetting to subtract Rf", "(Rm - Rf)"], "Beta multiplies the premium (Rm - Rf), not the whole market return.")]),
 ("index", "Sharpe's Single Index Model", [
   "To plan a wedding with 10 cooks, must you ask how each cook gets along with every other cook? Easier: ask how each one gets along with the head cook.",
   "Markowitz compares every share with every other share. William Sharpe compared each share with **one index**, such as the Nifty. Far fewer calculations.",
   "**Share return = Alpha + Beta x Market return + random error.** Alpha is the part that does not depend on the market.",
   "**Total variance = Beta squared x Market variance + Unsystematic variance.**"],
  [("q", "Sharpe's model relates each share to...", ["One market index", "Every other share", "The company's profit only"], "That single link is why it is called the Single Index Model."),
   ("n", "Alpha is 2%, beta is 1.2 and the expected market return is 10%. What return do you expect from the share?", 14, "%", "2 + 1.2 x 10 = 14. The average error is taken as zero."),
   ("n", "Beta is 1.2 and market variance is 25. What is the systematic variance?", 36, "", "1.2 x 1.2 = 1.44, and 1.44 x 25 = 36. Remember to square beta."),
   ("n", "Total variance is 50 and systematic variance is 36. What is the unsystematic variance?", 14, "", "50 - 36 = 14."),
   ("q", "What is the main advantage over the Markowitz model?", ["Fewer estimates and simpler calculation", "It removes all risk", "It needs no data"], "For 10 shares Markowitz needs 65 estimates; the index model needs 32.")]),
 ("evaluate", "Was the portfolio any good?", [
   "Two drivers reach Vapi in the same time, but one drove dangerously. Who did better? Judge the return **together with** the risk.",
   "**Sharpe ratio = (Rp - Rf) / SD.** Extra return for each unit of total risk.",
   "**Treynor ratio = (Rp - Rf) / Beta.** Extra return for each unit of market risk.",
   "**Jensen's alpha = actual return - CAPM return.** Positive means better than expected for its beta."],
  [("n", "Portfolio return 16%, risk-free rate 6%, SD 20%. What is the Sharpe ratio?", 0.5, "", "(16 - 6) / 20 = 0.5."),
   ("n", "Portfolio return 16%, risk-free rate 6%, beta 1.25. What is the Treynor ratio?", 8, "", "(16 - 6) / 1.25 = 8, with returns in percent."),
   ("n", "The portfolio earned 16%. CAPM says 13.5% was fair for its beta. What is Jensen's alpha?", 2.5, "%", "16 - 13.5 = 2.5. It did better than its market risk required."),
   ("q", "Which ratio uses total risk, that is, standard deviation?", ["Sharpe", "Treynor", "Jensen"], "Memory aid: Sharpe and Standard deviation both begin with S."),
   ("q", "A has a Sharpe ratio of 0.7 and B has 0.4. Which gave more reward per unit of total risk?", ["A", "B"], "Higher is better: more extra return for each unit of risk.")]),
]


def as_data():
    out = []
    for lid, title, cards, questions in LESSONS:
        items = []
        for q in questions:
            if q[0] == "q":
                items.append({"ask": q[1], "options": q[2], "why": q[3]})
            else:
                items.append({"ask": q[1], "number": q[2], "unit": q[3], "why": q[4]})
        out.append({"id": lid, "title": title, "cards": cards, "questions": items})
    return out
