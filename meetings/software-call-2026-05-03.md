# Flight Software Meeting Notes 2026-05-03

**Attendees:**
Manuel, Nate

## Summary
- Manuel has mainly been busy with the EPS layout and sourcing. Takes a bit longer, but no road blocks in sight. Moving as fast as he can. Funding is in place for Dev Kit 1 Batch 1.
- Nate collected feedback from Michael about the EPS: Current charging IC (BQ25306) is not ideal for solar, Michael recommends LT3652. Manuel is aware of that limitation and foresees Dev Kit v1 users to mainly use USB-C charging as solar panels are not available yet. More suitable charging module is on the roadmap.
- Command authentication is a concern for PROVES and BAC (Dorthak brought that question up recently); Nate is actively working on this for PROVES – once some flaws are fixed, that code could be re-used for BAC
- Nate thinks setting up a CI job for MkDocs on the runner should be no problem (thanks!). Manuel will ping him and Aychar when MkDocs is ready.
- Recent stale and out of bounds sensor reading discussion: Nate would just show the operator the readings from the sensor, but he appreciate the idea for metadata about staleness and clipping.
- Nate might bring Evan Jellison to the next call and do a lab tour

## Next meeting

**Sunday May 10, 17:00 UTC**