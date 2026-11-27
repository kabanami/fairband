"""The automatic refresh (spec 2026-11-27), in four modules:

- ``values`` reads and writes ``schedule.json``, the switch and the seconds between price updates;
- ``session`` holds the trading session's calendar, with the holidays and early closes FMP gives;
- ``prices`` holds the live prices in memory and reads FMP for them while a page asks;
- ``scheduler`` starts the day's price record after each close, on the server's worker.
"""
