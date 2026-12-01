"""The automatic refresh (spec 2026-11-27), in six modules:

- ``values`` reads and writes ``schedule.json``: the switch, the seconds between price updates,
  and the days between full refreshes and their time of day;
- ``session`` holds the trading session's calendar, with the holidays and early closes FMP gives;
- ``prices`` holds the live prices in memory and reads FMP for them while a page asks;
- ``full`` holds the rule of when the full refresh is due and when a failed or cancelled one holds
  it back;
- ``results`` holds the results check, which finds the companies with new statements and starts
  one scoped refresh of them;
- ``scheduler`` asks at each tick whether the full refresh, the day's price record or the results
  check is due, and starts it on the server's worker.
"""
