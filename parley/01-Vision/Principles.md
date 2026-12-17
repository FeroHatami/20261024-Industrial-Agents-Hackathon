---
tags: [vision, principles]
---
# Principles

1. **Code owns every binding number.** Cost, price, concession and accept/walk decisions are pure functions with tests. The model never invents a number. ([[ADR-0002-Code-Owns-Numbers]])
2. **Verify before you cite.** An argument leaves the system only after it is checked against data; unknown IDs and mismatched figures are dropped, not softened.
3. **Never leak.** No urgency, no budget, no missing alternative, no threats. A guard enforces it on every outgoing message.
4. **Branch on data, never on names.** Strategy depends on situation tags and numbers, not on supplier IDs, so it works on suppliers the system has never seen.
5. **Explain every move.** Each step emits an event with a one-line why. If it cannot be explained, it should not be sent.
6. **Fail safe.** On a timeout, an error or low confidence, fall back to a deterministic move or escalate. Never improvise with money.
7. **Autonomy is earned.** Start with approvals on everything; widen autonomy only where evaluation shows the agent beats the human baseline ([[ADR-0004-Autonomy-Levels]]).
8. **Test against a world, not a demo.** Use simulated suppliers with real structure and measure, rather than eyeballing a conversation ([[Evaluation]]).
9. **Small, replaceable parts.** The negotiation core does not know which ERP, mail system or model it runs on ([[ADR-0003-Environment-Interface]]).
10. **Honest claims.** Say what is measured and what is a vendor claim, in our notes and to customers.
