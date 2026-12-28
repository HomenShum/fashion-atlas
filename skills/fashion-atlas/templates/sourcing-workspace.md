# Private sourcing workspace

Copy this structure into an authorized private location, not a public repo. Use relative paths so a different host can reopen it.

```text
request.md           outcome, constraints, delivery routes, budget/date
references/          authorized source images or exact handles; image observations
catalog.jsonl        one card per vendor + variant + size + route
comparison.md        exact/analogue/unknown/rejected and reasons
board/               permitted actual product photos or links; separate AI approximations
decision.md          what is viable, what is not, next check
```

Catalog card key-value shape (unknown values use null with explanation):
- candidate_id; seller; product_name; model_id; variant; size; destination; condition
- source observations: source ID, direct URL, kind, checked time/timezone, exact variant
- visual: inspected view(s), each required cue match/difference/unobservable, model/color identity confidence
- fit: user's supplied measurement, garment/shoe measurement and method, units, fit assessment (not a guarantee), fit evidence
- material: disclosed composition and source, or unknown
- availability: selected variant/size current stock status (not branch inferred from online)
- cost: item, discount, shipping legs, taxes, duty, fees, currency, FX source/date, total verified/estimate/unknown, destination
- returns: condition/terms and return logistics, or unknown
- decision: exact / analogue / rejected / unresolved; shortlist / only-if / skip; reason, uncertainty, next fact

Never put private identities, reference photos, measurements, receipts, location, payment records or credential material into a published skill or repo. Public fixtures are invented and labelled synthetic. No automatic hosting, schedules or purchase permissions.
