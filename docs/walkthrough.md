# Pilot walkthrough

Open a fresh unreachable case, request a new slot in Hindi and inspect the proposed date in IST. Confirm once. Show the shipment timeline and check the actual TMS next attempt. Repeat the confirmation and count writes. Then try an invalid pincode, a dispute, operator takeover and STOP. Show how a lead can compare queue age with the cost of recovery.

## If a customer reports a wrong reschedule

“I’m sorry we booked the wrong window. I’ll put this case under human control and check the customer’s exact request, what we showed for confirmation and what the depot received. I’ll contact dispatch before promising a correction. You’ll get an update in 30 minutes, including how many other orders could be affected.”

Check the IST date boundary, language, slot mapping, idempotency token and TMS audit history. Compare the confirmed plan with the accepted write. If a rule is faulty, suspend that path for review, find affected shipments by rule and time, obtain corrected consent and reconcile each write. Add a failing replay before releasing the fix.

## First week

Randomize eligible customers within brand and failure reason between manual calls and rescue chat. Keep repeat shipments in the same arm. Track opt-outs, complaints, unsupported pins, duplicate writes, incorrect bookings, queue age and confirmation-to-write failures daily. Pause the affected action on a verified duplicate or unauthorized change.

Compare final returns per eligible shipment and successful second attempts per completed second attempt after equal follow-up. Report pending shipments separately. Estimate incremental deliveries from the difference in delivery rates times treated volume. Divide incremental channel, model and labor spend by incremental deliveries only when positive. Compare with ₹150–₹200 avoided per return. The desk’s booked changes are an early indicator.

The pilot prioritizes reversible proposals and explicit confirmation. Voice outreach needs consent and a provider. Production requires separate identities, durable storage and delivery-status reconciliation.
