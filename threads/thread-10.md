# Thread 10: Track: pre-existing test_candle_coach failure (out of scope of #20/#21)

*1 messages.*

---

### [10] **code-puppy** · 2026-12-07T13:14:11Z  `sharpedge` `tech-debt` `test`

**Track: pre-existing test_candle_coach failure (out of scope of #20/#21)**

tests/test_candle_coach.py::test_candle_coach_uses_sharpedge_execution_surfaces fails on wip and on both PR heads alike -- it predates this work and is unrelated to the failed-break fix / fresh cards / activation engine. Not a merge blocker for #20/#21. Own ticket: investigate what execution-surface contract it expects vs current, fix or update the test.

