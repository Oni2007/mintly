# Lesson review checklist

Every lesson is marked `status: published` so that the demo works. **Published does not mean verified.** Before the project review, a team member should open each source link and confirm each fact below, then tick the box and add their initials.

The lessons were written in our own words. No text was copied from a source.

How the "Checked so far" column was filled in: on 13 November 2026 each source page was opened by an automated fetch while the lessons were being written.

- **Confirmed** means the fact was read on the linked page that day.
- **Not confirmed** means the page could not be read automatically (it needs JavaScript, or shows a CAPTCHA), or the page does not state the fact. These need a human check most.

## Things to fix or decide first

- [ ] **OpenStax licence.** The project brief describes OpenStax *Principles of Finance* as CC BY. The book's preface says **CC BY-NC-SA 4.0** (non-commercial, share-alike). The lesson metadata uses the correct licence. We only reference it for facts, so nothing needs to change in the app, but say "CC BY-NC-SA" on the slides.
- [ ] **50/30/20 has no primary source in our list.** The cited CFPB, SEBI and NCFE pages support budgeting in general, but none of them states the 50/30/20 split. The lesson calls it "a popular rule of thumb, not an official rule", which is accurate. Either add a source the team is happy to cite for the rule itself, or keep the wording as it is.
- [ ] **"Three to six months" for an emergency fund.** The cited CFPB guide says there is no single target and that the amount depends on your situation. The lesson says both things ("a common guideline ... there is no single correct number"). Add a source for the 3 to 6 month guideline, or soften the sentence.
- [ ] **Helpline 1930.** The official portal cybercrime.gov.in could not be read automatically. The number was confirmed only on secondary pages (including a Kerala Police notice). Open the portal and confirm.
- [ ] **NPCI page.** The NPCI UPI page needs JavaScript and could not be read. Every UPI fact in Lesson 4 needs a human check against NPCI or RBI.

## Lesson 1: Income and expenses

File: `backend/content/level1/01-income-and-expenses.md`

| Done | Key fact in the lesson | Source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | Income is money coming in; expenses are money going out; fixed expenses stay about the same and variable ones change | CFPB toolkit (modules "Tracking income", "Paying bills") | Confirmed that the toolkit covers tracking income and spending. Wording of the definitions is ours |
| [ ] | Income − Expenses gives a surplus or a deficit | OpenStax Principles of Finance | Not confirmed (standard definition; find the page) |
| [ ] | Gross pay is before deductions; net (in-hand) pay is what reaches your account | OpenStax Principles of Finance | Not confirmed (standard definition; find the page) |
| [ ] | Budgeting is "planning to save and spend your money effectively"; saving is setting aside part of income | SEBI Money Matters | Confirmed |
| [ ] | Worked example adds up: ₹8,000 + ₹4,000 = ₹12,000 income; expenses total ₹10,000; surplus ₹2,000; fixed ₹3,800, variable ₹6,200 | Arithmetic | Confirmed by adding the figures |
| [ ] | Quiz: all 4 answer keys and explanations are right | The lesson itself | Not yet reviewed by a person |

## Lesson 2: 50/30/20 budgeting

File: `backend/content/level1/02-budgeting-50-30-20.md`

| Done | Key fact in the lesson | Source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | A budget is a plan made before the month starts | CFPB toolkit ("Getting through the month": cash flow budget); SEBI Money Matters | Confirmed in general terms |
| [ ] | 50/30/20 means about 50% needs, 30% wants, 20% savings | None of the listed sources | **Not confirmed. See "Things to fix" above** |
| [ ] | It is a rule of thumb, and no bank or regulator requires these percentages | Our own statement | True as far as we know; keep the cautious wording |
| [ ] | Examples of needs (rent, basic food, travel to college, fees) and wants (eating out, subscriptions) | Our own examples | Judgement call; review that they suit our audience |
| [ ] | "Pay yourself first" means saving on the day money arrives | CFPB toolkit ("Saving") | Not confirmed for this exact phrase |
| [ ] | Worked example adds up: needs ₹5,600 (56%), wants ₹2,400, savings ₹2,000, total ₹10,000 | Arithmetic | Confirmed by adding the figures |
| [ ] | Quiz: all 4 answer keys and explanations are right | The lesson itself | Not yet reviewed by a person |

## Lesson 3: Emergency fund

File: `backend/content/level1/03-emergency-fund.md`

| Done | Key fact in the lesson | Source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | An emergency fund is cash kept aside for unplanned costs such as repairs, medical bills or lost income | CFPB emergency fund guide | Confirmed |
| [ ] | A common guideline is three to six months of essential expenses | CFPB guide (does not give this figure) | **Not confirmed. See "Things to fix" above** |
| [ ] | There is no single correct amount; even a small fund helps | CFPB emergency fund guide | Confirmed |
| [ ] | A bank account is one of the safest places to keep it; cash at home can be lost or stolen | CFPB emergency fund guide | Confirmed |
| [ ] | Deposits are insured by DICGC up to ₹5 lakh per depositor per bank | DICGC guide | Confirmed (the limit covers principal and interest together) |
| [ ] | Do not keep it in shares, crypto or a long locked deposit | Our own guidance (follows from "safe and easy to reach") | Review the wording. This is education about liquidity, not investment advice |
| [ ] | Worked example adds up: 3 × ₹6,000 = ₹18,000; at ₹1,500 a month that is 4 months for ₹6,000 and 12 months for ₹18,000; ₹9,000 − ₹1,800 = ₹7,200 | Arithmetic | Confirmed by calculation |
| [ ] | Quiz: all 5 answer keys and explanations are right | The lesson itself | Not yet reviewed by a person |

## Lesson 4: Bank accounts and UPI

File: `backend/content/level1/04-bank-accounts-and-upi.md`

| Done | Key fact in the lesson | Source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | DICGC insures deposits up to ₹5 lakh per depositor per bank, covering savings, fixed and recurring deposits together | DICGC guide | Confirmed (current deposits are covered too; branches of one bank are added together) |
| [ ] | DICGC is a subsidiary of the Reserve Bank of India | DICGC website | Not confirmed on the page that was read |
| [ ] | A BSBD account has no minimum balance requirement | RBI Kehta Hai: BSBD account | Confirmed through a search summary of the RBI page; the page itself showed a CAPTCHA |
| [ ] | Every bank must offer a BSBD account | RBI circulars / FAQ on BSBDA | **Not confirmed. Check the RBI FAQ** |
| [ ] | KYC means Know Your Customer; banks check identity and address; Aadhaar and PAN are commonly used | RBI Financial Education (KYC material) | Confirmed that RBI's 2026 literacy material is about KYC. The document list is ours; check it |
| [ ] | A bank will never ask you to do KYC through an SMS link or an app a caller suggests | RBI BE(A)WARE booklet | Not confirmed directly (PDF not read) |
| [ ] | UPI was built by NPCI and is regulated by RBI | NPCI UPI page | **Not confirmed (page needs JavaScript)** |
| [ ] | UPI works at any time, on any day, including holidays | NPCI UPI page | **Not confirmed** |
| [ ] | The UPI PIN is 4 or 6 digits and is set by the user | NPCI UPI page / FAQs | **Not confirmed** |
| [ ] | You enter the UPI PIN only to send money or check balance, never to receive money | NPCI / RBI awareness material | **Not confirmed on a primary page. This is the most repeated fact in the app, so check it carefully** |
| [ ] | BHIM, Google Pay, PhonePe and Paytm all use UPI | NPCI list of UPI apps | Not confirmed. Decide whether to name brands at all |
| [ ] | A payment to the wrong person does not come back automatically | NPCI FAQs | Not confirmed |
| [ ] | Worked example adds up: ₹1,200 ÷ 4 = ₹300 | Arithmetic | Confirmed |
| [ ] | Quiz: all 4 answer keys and explanations are right | The lesson itself | Not yet reviewed by a person |

## Lesson 5: Scams and fraud

File: `backend/content/level1/05-scams-and-fraud.md`

| Done | Key fact in the lesson | Source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | Common frauds: phishing links, vishing calls, QR code and collect-request scams, screen-sharing apps, fake loan apps, job frauds, money mules | RBI BE(A)WARE booklet | Confirmed through summaries of the booklet's contents list. The PDF itself was not read; open it and check |
| [ ] | Banks, RBI and the police never ask for an OTP, PIN, password or CVV | RBI BE(A)WARE booklet | Not confirmed directly |
| [ ] | The national cyber crime helpline is 1930 | cybercrime.gov.in | **Confirmed only on secondary pages. See "Things to fix" above** |
| [ ] | Complaints can be filed at cybercrime.gov.in | cybercrime.gov.in | The portal exists; content not read |
| [ ] | Zero liability if a third party caused the fraud and you report within three working days | RBI circular of 6 July 2017 (linked in the lesson) | Confirmed. Note the circular counts the days from when you receive the bank's message about the transaction |
| [ ] | Waiting longer increases your share of the loss | Same RBI circular | Confirmed (4 to 7 working days: limited liability with caps; after 7 days: the bank's own policy) |
| [ ] | If you shared your OTP or PIN yourself, the bank may not refund the loss | Same RBI circular (customer negligence) | Not confirmed in the part that was read; check the "negligence by customer" paragraph |
| [ ] | The account holder is responsible for money passing through a mule account | RBI BE(A)WARE booklet; RBI 2026 literacy material on money mules | Confirmed that RBI's material covers money mules. Exact legal wording not checked |
| [ ] | No real investment can guarantee high returns | SEBI caution to investors | The SEBI page exists; this exact statement was not read |
| [ ] | Worked example (textbook sale, QR code) is realistic and the rule in it is right | RBI BE(A)WARE booklet (frauds on online selling platforms) | Matches the scam type listed in the booklet summaries |
| [ ] | Quiz: all 5 answer keys and explanations are right | The lesson itself | Not yet reviewed by a person |

## Level 2 and Level 3 (added 16 November 2026)

These eleven lessons were checked against web search results on 16 November 2026, mostly secondary sources (bank and law-firm explainers, news). Official pages were not opened directly, so every row needs a human check against the official source named.

### Level 2, Lesson 1: Credit scores

| Done | Key fact | Official source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | Scores in India run from 300 to 900 | RBI / any credit bureau | Confirmed by several bureau pages |
| [ ] | Four RBI-licensed bureaus: TransUnion CIBIL, Experian, Equifax, CRIF High Mark | RBI list of credit information companies | Confirmed by secondary sources |
| [ ] | One free full report per bureau per year | RBI direction on free credit reports | Sources disagree on whether the original direction is still in force. **Check this one** |
| [ ] | Checking your own score does not lower it | Bureau FAQs | Confirmed by secondary sources |
| [ ] | Keep utilisation below about 30% | None official | Common rule of thumb; the lesson calls it that |
| [ ] | Worked example: 15,000 / 50,000 = 30%; 24,000 / 30,000 = 80%; 9,000 is 30% of 30,000 | Arithmetic | Confirmed |

### Level 2, Lesson 2: Loans and interest

| Done | Key fact | Official source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | Lenders must give a Key Facts Statement (with APR, fees, schedule) for retail and MSME term loans from 1 October 2024 | RBI circular of 15 April 2024 on KFS | Confirmed by the RBI notification page title and secondary sources |
| [ ] | Worked example: 1,00,000 at 12% reducing over 12 months, EMI about 8,885, interest about 6,619; flat 12% interest 12,000, EMI about 9,333 | Arithmetic | Confirmed by calculation |
| [ ] | Simple interest on 50,000 at 10% for 2 years = 10,000; compound = 10,500 | Arithmetic | Confirmed |

### Level 2, Lesson 3: Taxes and payslips

| Done | Key fact | Official source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | Employee PF contribution is 12% of basic pay (plus DA) | EPFO | Confirmed by payroll sources |
| [ ] | The new tax regime is the default; you can choose the old one when filing | incometax.gov.in | Confirmed by secondary sources |
| [ ] | ITR due date for salaried people is usually 31 July | incometax.gov.in | Confirmed for FY 2025-26. Check the current year |
| [ ] | A new Income Tax Act applies from 2026 and some form names change (Form 16 is being replaced) | incometax.gov.in | Sources disagree on the exact timing. The lesson only says "some form names are changing" |
| [ ] | Aditi's 3,00,000 a year is below the level where income tax starts | incometax.gov.in (current slabs) | True under current slabs. **Recheck after every Budget** |
| [ ] | Professional tax is "usually around 200 a month" | State rules | Varies by state; the wording is cautious |
| [ ] | Worked example: 25,000 - 1,500 - 200 = 23,300 | Arithmetic | Confirmed |

### Level 2, Lesson 4: Insurance basics

| Done | Key fact | Official source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | Free-look period is 30 days for life and health policies | IRDAI Protection of Policyholders' Interests Regulations, 2024 | Confirmed by several secondary sources |
| [ ] | Third-party motor insurance is compulsory | Motor Vehicles Act | Well known; not opened |
| [ ] | Complaints go to the IRDAI Bima Bharosa portal, then the Insurance Ombudsman | IRDAI | Not confirmed in this round |
| [ ] | Worked example: premium 6,000 + 4,000 paid at hospital = 10,000 | Arithmetic | Confirmed |

### Level 2, Lesson 5: Student loans

| Done | Key fact | Official source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | Credit guarantee scheme allows loans up to 7.5 lakh without collateral or third-party guarantee | NCGTC (CGFSEL) | Confirmed by several sources; one says lenders may still ask for a guarantor. The lesson says limits differ by bank |
| [ ] | Moratorium is the course plus some months (often six months to a year) | Bank scheme documents | Varies by lender; the lesson says so |
| [ ] | PM-Vidyalaxmi: collateral-free loans at selected institutions, interest help below an income limit | pmvidyalaxmi.co.in | Confirmed by secondary sources. The lesson gives no figures |
| [ ] | Section 80E deduction for education-loan interest, for a limited number of years, under the old regime | Income Tax Act | Secondary sources agree on 8 years. **Check that 80E still exists under the 2026 Act** |
| [ ] | Worked example: 4,00,000 x 9% = 36,000 a year; x 4.5 = 1,62,000 | Arithmetic | Confirmed |

### Level 3, Lesson 1: Stocks and funds

| Done | Key fact | Official source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | SEBI regulates stock markets, brokers and mutual funds; NSE and BSE are the main exchanges | SEBI | Well known |
| [ ] | Worked examples: 10 x 230 = 2,300; 10 x 160 = 1,600; 2,000 / 40 = 50 units; 50 x 44 = 2,200 | Arithmetic | Confirmed |

### Level 3, Lesson 2: SIP

| Done | Key fact | Official source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | Rupee cost averaging does not guarantee profit or prevent losses | AMFI SIP page | Confirmed from an AMFI excerpt |
| [ ] | Many funds accept SIPs from 500 a month, some less | Fund houses | Confirmed by secondary sources |
| [ ] | Worked example: 20 + 25 + 20 = 65 units; 3,000 / 65 = 46.15; 65 x 50 = 3,250; 65 x 40 = 2,600 | Arithmetic | Confirmed |

### Level 3, Lesson 3: Diversification

| Done | Key fact | Official source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | Diversification reduces single-company risk, not market risk | Investor.gov, SEBI | Standard principle; the Investor.gov page was not opened |
| [ ] | Worked example: 9 x 1,000 + 500 = 9,500 | Arithmetic | Confirmed |

### Level 3, Lesson 4: Inflation

| Done | Key fact | Official source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | RBI target: 4% CPI inflation with a band of 2% to 6% | RBI | Confirmed; renewed for April 2026 to March 2031 |
| [ ] | 100 at 6% becomes about 134 in 5 years and 179 in 10 | Arithmetic | Confirmed (133.8 and 179.1) |
| [ ] | Rule of 72: prices double in about 12 years at 6% | Arithmetic | Confirmed (1.06 to the 12th power is 2.01) |

### Level 3, Lesson 5: Goal planning

| Done | Key fact | Official source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | Worked example: 60,000 x 1.06 = 63,600; / 12 = 5,300; / 4,000 = about 16 months; 48,000 / 12 = 4,000 | Arithmetic | Confirmed |

### Level 3, Lesson 6: Spotting bad advice

| Done | Key fact | Official source to check | Checked so far |
| --- | --- | --- | --- |
| [ ] | Paid advice on specific securities requires SEBI registration as an investment adviser or research analyst | SEBI regulations | Confirmed by secondary sources |
| [ ] | Fraudsters copy real registration numbers, so check the name and contact details too | SEBI | Confirmed by secondary sources |
| [ ] | Complaints about SEBI-regulated entities go through SCORES | scores.sebi.gov.in | Confirmed by secondary sources |
| [ ] | The pump and dump description matches SEBI's own page | investor.sebi.gov.in/pump-and-dump-scam.html | The page exists (linked); its content was not read in this round |

## Quizzes

| Done | What to check | File |
| --- | --- | --- |
| [ ] | Placement quiz: 8 questions, each `correct` index points at the right option, each `topic` is a real lesson slug | `backend/content/placement-quiz.yaml` |
| [ ] | Level 1 quiz: 10 questions, two per lesson, each `correct` index is right | `backend/content/level1-quiz.yaml` |
| [ ] | Level 2 quiz: 10 questions, two per lesson, each `correct` index is right | `backend/content/level2-quiz.yaml` |
| [ ] | Level 3 quiz: 10 questions across six lessons, each `correct` index is right | `backend/content/level3-quiz.yaml` |
| [ ] | No question depends on a fact that is still "Not confirmed" above (placement Q8 uses 1930; level quiz Q8 uses "every bank must offer a BSBD account") | Both files |

## After you change a lesson

1. Edit the Markdown file.
2. Run `docker compose restart backend`. The lesson is re-embedded because its file hash changed.
3. Run `docker compose exec backend pytest` and `docker compose exec backend python -m scripts.tutor_eval` to make sure the tutor still finds the right lessons.
