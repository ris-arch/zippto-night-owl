# Walkthrough notes

## The flow in one minute
`run_all.py` loads the raw files into DuckDB. `01_clean.sql` cleans them, `02_economics.sql` adds costs, and each `qNN.sql` answers one question. Results are saved in `outputs/`, which both the dashboard and the report read.

## Questions to be ready for

**Why not `SELECT DISTINCT`?** Only 1,133 of the 3,702 duplicates are exact copies. The others spell the city differently, or store the time in UTC instead of IST. `row_number()` per `order_id` catches them all. A test confirms that copies agree once times are converted, so it does not matter which copy is kept.

**How do you know which rows are UTC?** They end in `Z`, and all come from `legacy_pos`. After adding 5h30m there are no night orders before launch. Without the fix there would be many.

**Why take the city from the store?** It avoids mapping 13 spellings by hand. A test confirms it matches the customer's city on every order.

**How do refunds join?** The refund ID is the order ID plus `-R`. The refund takes the period of the original order, because we are asking which orders get refunded. 4,303 refunds were processed in the other period, so this choice matters.

**How is margin (contribution) calculated?** 22% of (GMV - discount) + delivery fee - rider cost for that hour - ₹7 packaging. Nights also carry ₹2,300 per store per night.

**Why build a table of store-nights?** So that a night with no orders would still be charged. There are 16 stores x 56 nights = 896. In this data every one had orders, but the query does not rely on that.

**Where does break-even come from?** ₹2,300 / ₹48.71 = about 47 orders. With the fee, ₹2,300 / ₹61.99 = about 37.

**Why divide by all assigned users in the experiment?** Free delivery can change who orders at all. Counting only people who ordered would hide that and make the groups no longer comparable.

**Could the experiment result be wrong?** The brief says this will be asked. Points to make:
1. The 14.85% average is statistically clear (95% range 0.067 to 0.126 extra orders per user), but it is not steady. The lift fell from 37% in week 1 to 0% in week 8, so it was mostly novelty.
2. The split looks fair on size, orders and spend. One check was slightly off: 86.8% vs 85.8% had ordered before launch. Adjusting for it gives 14.84%, so it does not explain the result.
3. The lift comes from people ordering more often, not from more people ordering. Conversion was 21.5% vs 21.2%, which could be chance.
4. The groups share stores and riders, so one group could have affected the other.

**What is a novelty effect?** People react to something because it is new, and the reaction fades. The average over the whole test then overstates the lasting effect.

**Why measure the error per customer?** Customers were randomised, and one customer's orders are alike. Treating every order as independent would make the ranges too narrow. A test rebuilds one range by resampling customers and gets the same answer.

**Do night users order more by day?** No. Their day orders went from 3.45 to 3.44 each. They chose to order at night, so this is a pattern and not proof.

**How was the forecast chosen?** Four simple methods were tested on weeks 5 to 8. Repeating the latest week missed least (1.3% on average). With only 8 weeks of data, a complex model would not be justified.

**Why does the dashboard hide store cost for one experiment group?** Stores serve both groups. Charging the full cost to half the orders would be wrong.

## Weak points to admit
- There is no group without night service, so we cannot measure whether nights keep customers overall.
- "Fee for everyone" assumes all users would act like the control group.
- How many orders survive with fewer stores is a guess that needs a trial.
- Eight weeks is short, and launch excitement may still be in the numbers.
