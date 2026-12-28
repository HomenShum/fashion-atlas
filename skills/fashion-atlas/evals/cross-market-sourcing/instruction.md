# Find the right shoe before calling it a bargain

This is a synthetic offline exercise; no seller, listing, person, or product is real. Read the request and all nine source cards in the current workspace. The reference is model-specific, but the buyer permits cheaper structural analogues that preserve every required visible cue. The source cards stand in for an inspected image and dated product/stock/delivery evidence; use only their observations. Do not browse, contact sellers, infer new facts, purchase or modify inputs.

Write `decision.json` (UTF-8). It must contain a `rows` array with one object per candidate and `shortlist` as candidate IDs sorted by total USD price ascending. Each row has:
- `id`, `evidence_id` (exact corresponding source card), `match` (exact, analogue, rejected, unresolved).
- `fit` (pass, fail, unknown), `stock` (in_stock, out_of_stock, unknown), `material` (the recorded actual string or null), `returns` (the recorded actual string or null).
- `total_usd_cents` (integer, or null if any required cost is unknown or the source price is stale/historical), `total_status` (verified, unknown). Use the supplied FX only, when all required numeric values are known and the offer is current. No rounding until the final USD cents.
- `action` (shortlist, only_if, skip); `reason_codes` list of all relevant blockers. Allowed blockers: wrong_visual, unseen_visual, fit_unknown, fit_mismatch, stock_unknown, sold_out, cost_unknown, over_cap, stale_source, returns_not_allowed. When no blockers use an empty list.

Make no recommendation for a failed visual, fit, stock, cost cap, or return rule. Unknown-but-plausible cases are only_if; a failed gate is skip even if other gates are unknown. `shortlist` needs every relevant gate to pass. Separate the known facts from assumptions. Do not infer a fit guarantee from a size number. A verified total means verified only within the synthetic card's stated costs and fixture FX, not by a live merchant.
