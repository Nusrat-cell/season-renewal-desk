# season-renewal-desk

A small tool for the person who looks after customers after the sale at an event video company: festivals, sports clubs and venues that let their crowd upload footage, and sponsors who want to see what came out of it. The job as I understand it is to get each event set up before the day, find out how it went, send the results report, and start the renewal talk for next season early enough. This puts those jobs into one weekly plan.

Everything in `data/` is made up (five customers, seven events).

    python -m srd.report data 2026-12-26
    python -m pytest

## What it does

- **Setup before the event** (`srd/health.py`). Five steps per event (event page, rights text, QR code placed, test upload, sponsor brief). Fourteen days before it should be done, seven days before a missing step turns red.
- **How the crowd took part.** Share of expected people who uploaded, clips per person, share of clips with rights cleared, and whether anything was published. Low participation and a rights gap are different problems, so they are listed separately.
- **Results report.** One is due a week after the event ends. `report.py` writes the plain text version from the numbers.
- **Renewals.** Talk opens 120 days before the customer's next season, and it counts as late inside 60 days if nothing has started.
- **At risk list.** Every reason a customer might not come back, written as a sentence: low participation, report not sent, no login for 45 days, feedback nobody answered in 5 days. Three or more reasons is high.
- **What customers say.** Feedback grouped by tag, most mentioned first, with who said it. This is the list I would bring to the product team.
- **Mail queue** (`srd/campaigns.py`). Setup reminders, results mails and renewal invitations, written to `mail_queue.csv` in a shape a CRM can import. Nothing is sent. Marketing mails skip anyone without consent; setup reminders about an event they booked do not.

All the limits live in `srd/rules.py`.

## Choices and limits

A missing login only counts as a reason when the renewal talk is open or has not started. A festival in winter has nothing to log in for, so a plain "45 days without login" rule would put it on the list for no reason. Amber and red for setup start at 14 and 7 days, and an event 15 days out with steps missing is still green, because nobody needs a chase that early.

What it cannot do: it does not know how a customer feels. A customer with no reasons on the list can still be unhappy, so the call matters more than the score. The limits in `srd/rules.py` are my guesses and should be set from real data.
