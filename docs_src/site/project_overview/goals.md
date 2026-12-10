# Goals

## What the paper claims

The Federal Open Market Committee (FOMC) is the committee of the Federal Reserve
that sets U.S. monetary policy. It has eight scheduled meetings a year, and since
1994 it announces its decision on the last day of each meeting.

Lucca and Moench (2015) report that the S&P 500 earns about half a percent, in
excess of the risk-free rate, in the 24 hours before each scheduled announcement:
from 2pm on the day before to 2pm on the announcement day. On all other days the
average is close to zero. The return is earned before the decision is known and it
does not reverse afterwards. The same pattern appears in other countries' stock
indexes, but not in U.S. interest rates and not before other economic data releases.

## What the project delivers

1. **Replication.** Tables 1, 2, 4, 5, 6, 7, 8 and 12 and Figure 1 of the paper,
   rebuilt from raw data, each compared with the paper's numbers within a tolerance
   that was fixed before our own numbers were computed.
2. **Update.** The same exhibits on data through the end of our sample, to see
   whether the result held up after the paper was published.
3. **Extension.** Described in the Extension section of the README and of the report.
4. **A pipeline that runs from a clean copy.** One command, `doit`, pulls the data,
   builds every table and figure, runs the tests, compiles the report and builds
   this site.
