# Walkthrough notes

## The flow in one minute
`run_all.py` loads the raw files into DuckDB. `01_clean.sql` cleans them, `02_economics.sql` adds costs, and each `qNN.sql` answers one question. Results are saved in `outputs/`, which both the dashboard and the report read.

## Questions to be ready for

**Why not `SELECT DISTINCT`?** Only 1,133 of the 3,702 duplicates are exact copies. The others spell the city differently, or store the time in UTC instead of IST. `row_number()` per `order_id` catches them all. A test confirms that copies agree once times are converted, so it does not matter which copy is kept.

**How do you know which rows are UTC?** They end in `Z`, and all come from `legacy_pos`. After adding 5h30m there are no night orders before launch. Without the fix there would be many.

**Why take the city from the store?** It avoids mapping 13 spellings by hand. A test confirms it matches the customer's city on every order.

**How do refunds join?** The refund ID is the order ID plus `-R`. The refund takes the period of the original order, because we are asking which orders get refunded. 4,303 refunds were processed in the other period, so this choice matters.

**How is contribution calculated?** 22% of (GMV - discount) + delivery fee - rider cost for that hour - ₹7 packaging. Nights also carry ₹2,300 per store per night.

**Why build a table of store-nights?** So that a night with no orders would still be charged. There are 16 stores x 56 nights = 896. In this data every one had orders, but the query does not rely on that.

**Where does break-even come from?** ₹2,300 / ₹48.71 = about 47 orders. With the fee, ₹2,300 / ₹61.99 = about 37.

**Why divide by all assigned users in the experiment?** Free delivery can change who orders at all. Counting only people who ordered would hide that and make the groups no longer comparable.

**Is the lift real?** The 95% range for the difference is 0.067 to 0.126 orders per user, which excludes zero. For day orders the range is -0.026 to 0.091, which includes zero.

**Why does the dashboard hide store cost for one experiment group?** Stores serve both groups. Charging the full cost to half the orders would be wrong.

## Weak points to admit
- There is no group without night service, so we cannot measure whether nights keep customers overall.
- "Fee for everyone" assumes all users would act like the control group.
- How many orders survive with fewer stores is a guess that needs a trial.
- Eight weeks is short, and launch excitement may still be in the numbers.
