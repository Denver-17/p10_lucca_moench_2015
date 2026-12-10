# Methodology

## One regression

Every table is a version of the same regression. A return (or a change in an
interest rate) is regressed on a constant and a dummy variable that is one in the
pre-FOMC window and zero otherwise. The coefficient on the dummy is the difference
between the average in pre-FOMC windows and the average at all other times.
Standard errors are robust to heteroskedasticity (Huber-White).

What changes from table to table is the left-hand variable, the sample, and the
definition of the window:

- **Table 2** uses S&P 500 returns over several windows around the announcement.
- **Table 4** uses other sample periods back to 1960.
- **Table 5** adds dummies for the five days before and after.
- **Table 6** uses foreign stock indexes.
- **Table 7** replaces the FOMC with nine other economic data releases.
- **Table 8** uses Treasury yields and money market futures.
- **Table 12** re-estimates the regression using only data available at each date.

## Returns and samples

Returns are log returns in percent. An excess return is the return minus the
risk-free rate. The paper's samples end in March 2011; the update runs the same
code through the end of our data. From April 2011 the statement is not always
released at 2:15pm, so in the update the window ends 15 minutes before each
meeting's own scheduled release time.

## Where we differ from the paper

- Intraday stock prices start in September 2003. Before that, where the paper uses
  the 2pm-to-2pm return, we use the close-to-close return on the announcement day.
- We have no intraday interest rates. In Table 8 the dummy is on the last full
  trading day before the news, so that the change cannot contain the market's
  reaction to the statement. The version with the dummy on the announcement day is
  reported next to it.
- Days that the paper removes from its sample are removed from ours.

## Tolerances and tests

The paper's numbers are typed into `src/paper_values.py` together with the
tolerance for calling a number a match. No tolerance was changed after a result was
seen; the report states when each one was fixed and names the one check that was added
afterwards. Unit tests check the code on small made-up inputs.
Validation tests check the data against something known independently, for example
a second source for the same series.
