# CFO memo: Zippto Night Owl

**To:** CFO  |  **Period:** 28 September to 22 November 2026 (8 weeks)

**Recommendation: charge the delivery fee at night, keep nights in Bengaluru and Mumbai, and pause them in Gurugram and Hyderabad.** On the last 8 weeks' demand, this would turn a ₹6.3 lakh loss into a gain of about ₹0.7 lakh.

**Nights lose money today.** A night order loses ₹21.52. A day order earns ₹97.17.

**The problem is too few orders, not bad orders.** Each night order earns ₹48.71 after rider and packaging costs. Keeping a store open costs ₹2,300 a night, so a store needs about 47 orders to break even. The average is 33.

**Free delivery makes it worse.** It raised night orders per user by 14.85%, but lost the ₹25 fee on every order. Night contribution per user, before store cost, fell from ₹40.30 to ₹27.82. With the fee, break-even drops to about 37 orders.

| City | Orders per store now | Expected with fee | Break-even with fee | 8 weeks as run | 8 weeks with fee |
|---|---:|---:|---:|---:|---:|
| Bengaluru | 45.0 | 42.6 | 37.2 | -₹17,816 | +₹75,430 |
| Mumbai | 40.1 | 36.7 | 37.1 | -₹84,422 | -₹6,086 |
| Gurugram | 23.4 | 21.1 | 37.7 | -₹2,65,380 | -₹2,26,502 |
| Hyderabad | 22.6 | 21.5 | 36.3 | -₹2,63,896 | -₹2,10,871 |

**Growth is partly right about habit.** 85.7% of night customers ordered at night again. But night orders per store have not grown since launch, and free delivery did not clearly add day orders. Even the top of the likely range (0.09 extra day orders per user, worth about ₹9) would not cover the ₹12.48 it costs per user.

**What would change this advice**

- **Gurugram and Hyderabad could return with 2 stores each instead of 4**, if those stores kept about 89% and 85% of the orders expected with the fee. That needs a trial.
- **Mumbai is right on the line.** We expect about 37 orders per store with the fee, which is almost exactly break-even. Review it after 4 weeks, and pause it if orders are clearly below that.
- **Not measured:** whether having a night service wins or keeps customers overall. Every customer could order at night, so there is no group to compare with.

<div class="page"></div>

# The 12 answers

"Night" means 00:00 to 04:00 IST. "Since launch" means from 28 September 2026. The query for each answer is on the pages that follow and in the `sql/` folder.

{{ANSWERS}}

# How the data was cleaned

| Problem | What I found | What I did |
|---|---|---|
| Duplicate rows | 3,702 extra rows. Only 1,133 were exact copies | Kept one row per order ID |
| UTC timestamps | 102,224 rows, all from the `legacy_pos` system | Added 5 hours 30 minutes |
| City spellings | 13 spellings of 4 cities | Used the city of the store |
| Test orders | 917 rows | Removed |
| Cancelled orders | 8,793 rows | Left out |
| Refunds | 10,005 after cleaning, each matching a delivered order | Joined to the original order |

After the timezone fix there are no night orders before launch, which is what we should see.

# Choices that affect the numbers

- **Refunds (Q2 and Q9)** count in the period of the original order. Using the time of the refund instead would give 3.71% for night and 1.66% for day.
- **Contribution (Q6 and Q7)** follows the cost sheet formula, which does not deduct refunds. Taking back the 22% margin on refunded goods would give -₹24.36 for night and +₹94.88 for day.
- **Duplicates (Q10)** include 17 copies of test orders.
- **The experiment (Q12)** divides by every assigned user, including those who never ordered at night. The 14.85% lift is statistically clear: the 95% range is 0.07 to 0.13 extra orders per user.
- **"With fee" figures** assume everyone would behave like the control group, who paid the fee.

<div class="page"></div>

# Queries

{{QUERIES}}
