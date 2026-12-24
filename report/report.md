# CFO memo: Zippto Night Owl

**To:** CFO  |  **Period:** 28 September to 22 November 2026 (8 weeks)

**Decision: charge the delivery fee at night, keep nights in Bengaluru and Mumbai, and pause them in Gurugram and Hyderabad.** On the last 8 weeks' demand, this would turn a ₹6.3 lakh loss into a gain of about ₹0.7 lakh.

**Evidence 1: nights lose money because stores are too quiet.** A night order loses ₹21.52, while a day order earns ₹97.17. Each night order does earn ₹48.71 after rider and packaging costs, but a store costs ₹2,300 a night. It needs about 47 orders to break even and gets 33.

**Evidence 2: free delivery costs money, and its effect wore off.** It brought 14.85% more night orders per user over 8 weeks, but the lift fell from 37% in week 1 to zero in week 8. It earned ₹12.48 less per user, and did not clearly bring in new night buyers.

**Evidence 3: two cities can pay their way, two cannot.** With the fee, a store needs about 37 orders a night.

| City | Orders per store now | Expected with fee | Break-even with fee | 8 weeks as run | 8 weeks with fee |
|---|---:|---:|---:|---:|---:|
| Bengaluru | 45.0 | 42.6 | 37.2 | -₹17,816 | +₹75,430 |
| Mumbai | 40.1 | 36.7 | 37.1 | -₹84,422 | -₹6,086 |
| Gurugram | 23.4 | 21.1 | 37.7 | -₹2,65,380 | -₹2,26,502 |
| Hyderabad | 22.6 | 21.5 | 36.3 | -₹2,63,896 | -₹2,10,871 |

**Is it building a habit?** 85.7% of night customers ordered at night again. But total night orders have slipped since launch, and night users do not order more during the day than they did before.

**Risks**

- **Mumbai only just breaks even.** Review it after 4 weeks, and pause it if orders per store are clearly below 37.
- **Pausing may lose some customers.** Every customer could order at night, so we have no group without the service to compare with.
- **The with-fee figures assume** everyone behaves like the customers who paid the fee.
- **We may give up a fixable market.** Gurugram and Hyderabad could work with 2 stores each instead of 4, if those kept about 89% and 85% of the orders expected with the fee. Trial this before closing for good.

<div class="page"></div>

# The 12 answers

"Night" means 00:00 to 04:00 IST. "Since launch" means from 28 September 2026. Each query is printed at the end of this report and saved in the `sql/` folder.

{{ANSWERS}}

# Data quality

{{data_quality}}

- **The time fix matters most.** Without it, 12,071 orders since launch would be in the wrong period, and there would be 23,876 night orders instead of 29,343. After the fix there are no night orders before launch, as expected.
- **Duplicates are easy to undercount.** Only 1,133 of the 3,702 are exact copies. The others spell the city differently or store the time in the other time zone.
- **Test orders:** 917 raw rows, of which 17 had already gone as duplicates.
- **Refunds:** every one matches a delivered order.

# Unit economics

Net revenue is 22% of (GMV - discount), plus the delivery fee. Margin takes off rider, packaging and night store costs. All figures are ₹ per order.

{{margin_build_up}}

**Are night orders margin-positive? No.** They are positive before store cost (₹48.71) and negative after it (-₹21.52). Every other hour band makes ₹95 to ₹99 per order. Margin per order by hour band and city:

{{margin_by_city}}

# Experiment: free delivery against control

**Was the split fair? Yes, with one small difference.** Group sizes, orders and spend before launch all match. Slightly more free-delivery users had ordered at least once before (z above 1.96). Adjusting for this gives a lift of 14.84%, so it does not change the result.

{{experiment_balance}}

**What did free delivery change?** It made existing night buyers order more often. It did not clearly bring in new buyers, raise order value or add day orders. Night margin per user fell by 31%.

{{experiment}}

Margin is before night store cost. Customers were randomised, not orders, so the ranges are worked out per customer.

**Did it last? No.** The lift shrank from 37% in week 1 to zero in week 8. This looks like a novelty effect.

{{experiment_weekly}}

**Could this result be wrong?**

- The 14.85% average is statistically clear but hides the fade. It should not be used to plan future demand.
- Weekly ranges are wide. The trend matters more than any single week.
- Order frequency compares only people who bought at night, so it is less certain than the per-user results.
- Seven measures were tested, so one borderline result could be luck. The main ones are far from borderline.
- Both groups share stores and riders, so extra orders from one group could slow deliveries for the other.

# Bonus analysis

**Do night users order more during the day too? No sign of it.** This compares each customer with themselves in the 8 weeks before and after launch. Night users chose to order at night, so this shows a pattern, not a cause.

{{night_users_by_day}}

**Night orders for the next 4 weeks, if nothing changes.** The forecast repeats the latest week. In a test on weeks 5 to 8, that missed by 1.3% on average, better than a 2-week average (1.9%), a 4-week average (3.4%) or a straight line (6.1%). The range is the biggest miss in that test. It does not allow for holidays or for changing the fee.

{{forecast}}

At 31.6 orders per store-night, nights would keep losing money.

# AI judgment

**Where AI helped.** An AI assistant (Claude Code) wrote the SQL, the dashboard, the tests and the first draft of this report.

**How it was checked.**

- The 12 answers were recalculated in plain Python, without the SQL, and compared.
- Automated tests check the data, the cleaning steps, the margins and the dashboard filters.
- One confidence interval was rebuilt by resampling customers 400 times.
- The project was rebuilt from a fresh copy, and the live dashboard was compared with the report.

**Where it was wrong.** The AI's first version of this report gave the 14.85% lift as the effect of free delivery, and stopped there. Checking it against the brief, week by week, showed the lift had faded to zero by week 8. That turned "free delivery buys extra orders at a loss" into "by week 8 there is no sign that it buys any".

It also made Mumbai look profitable in the first memo, by comparing today's orders (40.1) with the break-even after adding the fee (37.1). Charging the fee loses some orders too, so the fair comparison is 36.7.

# Choices that affect the numbers

- **Refunds (Q2 and Q9)** count in the period of the original order. Using the time of the refund instead would give 3.71% for night and 1.66% for day.
- **Margin (Q6 and Q7)** follows the cost sheet formula, which does not deduct refunds. Taking back the 22% margin on refunded goods would give -₹24.36 for night and +₹94.88 for day.
- **Duplicates (Q10)** include 17 copies of test orders.
- **The experiment (Q12)** divides by every assigned user, including those who never ordered at night.

<div class="page"></div>

# Queries

{{QUERIES}}
