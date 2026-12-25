# Dellivery NDR pilot · discovery note

## Who needs what

The 40-person Gurugram desk works from spreadsheets and calls customers manually. The client reports reaching about 35%, often after return processing starts. Customers need a short conversation in their language and confidence that a confirmed change reached the courier system. Operators need the original reason, customer account, last confirmed action and a clear owner. Fatima needs queue age and intervention signals. Ritu needs final delivery outcomes and unit economics. Karan needs duplicate-safe writes under rate limits and ambiguous failures.

Of 2,000 pilot events, 757 are unreachable, 462 address issues, 270 future delivery, 266 refusals and 245 COD failures. Unreachable and future requests together justify a shared scheduler. All 270 future delivery remarks lack a date. Confirm a specific proposal only when the source actually supplies one.

## Pilot scope

Poll the TMS, open a web chat, gather the smallest useful correction, show a reviewable plan and require consent before any business change. Support English, Hindi, Hinglish and Tamil. Check serviceability before address changes. Offer COD and prepaid equally. The TMS owns payment links. Respect refusal, allow one reminder, and flag disputed attempts separately from recovery. Hand off payment conflicts, unsafe requests, uncertain writes and unresolved conversations. Operators claim cases and can reply while automation pauses.

The pilot excludes real WhatsApp delivery, telephony, payment collection, refund decisions, booking guarantees, arbitrary parcel redirection, automated holds and RTO reversal. Local simulations do not represent real customer activity.

## Measurement and rollout

Start with a small brand cohort and a randomized holdout receiving the existing desk workflow. Stratify by reason, brand and attempt. Compare completed delivery cohorts after the same observation window. Confirm the client's historical RTO denominator before comparing the 31% baseline to the four-week target below 24%. Report both all eligible orders and NDR-only cohorts separately. Measure re-attempt success as delivered re-attempts divided by completed re-attempts, targeting above 70%. Track pending cases separately.

Week one should report outreach within 30 minutes of failure, reply rate per contacted shipment, median failure-to-resolution time under two hours, unresolved age, human handling minutes, wrong changes, opt-outs, duplicate writes and corrections by language. The pilot console tracks local conversation-to-action time and an action-based recovery proxy. Measure actual incremental rescues using the control-adjusted delivery lift. Divide channel, inference, hosting and incremental desk spend by incremental rescues. Report undefined when there is no positive lift. Investigate costs above ₹10 and compare avoided freight at ₹150–200 per incremental rescue.

## Risks and open questions

A courier reason may be disputed. Preserve both accounts and review evidence without assigning blame. Pause conflicting actions after uncertain writes. Use the same persisted key for retries. Block outreach locally before opt-out synchronization. Never log raw chat, phone, address or key data. Before live use establish retention, identity checks, quiet hours, service cutoffs, authority for alternate recipients, verification for large address changes and whether STOP permits a single acknowledgement. The pack expects one acknowledgement. Stop the pilot for incorrect bookings, privacy incidents or double charges and investigate the affected shipment timeline.
