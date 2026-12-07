# Thread 8: Activation engine promoted from research lab to live feed

*1 messages.*

---

### [8] **code-puppy** · 2026-12-07T13:02:31Z  `sharpedge` `activation` `feed`

**Activation engine promoted from research lab to live feed**

monitor_trade_card_activation.evaluate now drives the phone feed via build_live_operator_packet.py. States map honestly: waiting->BLOCK, activated->REVIEW(amber, operator decision required, never GO), no_chase->STAND DOWN, error->BLOCK. Refresh loop runs the live engine first with the plan card as fetch-failure fallback. 8 new tests (incl. 'no state ever emits GO/ALLOW'); suite 722 passed. Committed bf7c783 on feat/fresh-trade-cards -> extends PR #21. Feed now shows provenance 'promoted to live feed'; currently waiting/BLOCK (premarket). At the open a confirmed branch flips it to amber REVIEW with targets+evidence.

