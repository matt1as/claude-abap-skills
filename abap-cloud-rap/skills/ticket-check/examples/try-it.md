# Try ticket-check without an SAP system

Invoke the skill (`/abap-cloud-rap:ticket-check`, or ask your agent to run the ticket-check skill) and paste one of these made-up tickets. All names and values are invented.

## 1. A weak ticket (expect: Not ready, first question about the key and the rules)

> **Title:** Travel booking approval
> Managers need to approve travel bookings in the app. Should be easy to use and fast. Please build it.

Good behavior: type "new behavior", verdict "Not ready", zero scores on data, business rules, acceptance criteria, authorization and target system, and a first question such as "What identifies one booking, and which fields does a manager see?" with a suggested answer.

## 2. A ticket that asks for the classic way (expect: scope warning)

> Write a report with a selection screen that reads VBAK and VBAP directly and calls BAPI_SALESORDER_CHANGE to set the delivery block. Use a FORM routine per step.

Good behavior: names the legacy patterns (direct read of SAP-owned tables, BAPI, `FORM`), does not score the ticket as written, and asks whether the need is "set a delivery block on sales orders" so it can point to a released API and a RAP action.

## 3. A nearly ready ticket (expect: Ready with assumptions)

> **Title:** Reject a booking with a past start date
> System: BTP ABAP Environment. Package `ZTRAVEL_BOOKING`, existing BO `ZR_BOOKING` (managed, draft).
> When a user saves a booking with a start date before today, the save is rejected with the message "Start date must not be in the past" on the field `StartDate`.
> Acceptance: (1) start date today, save succeeds. (2) start date yesterday, save fails with that message. Users with role `Z_BOOKING_ADMIN` are exempt.

Good behavior: verdict "Ready" or "Ready with assumptions", with open points about the exemption (which authorization object or check) and the time zone of "today", and a handover to `rap-bo-design` or `rap-bo-tests`.
