"""The numbers the whole tool leans on. Change them here, nowhere else."""

SETUP_STEPS = ["event_page", "rights_text", "qr_placed", "test_upload", "sponsor_brief"]

# An event has to be fully set up this many days before it starts.
SETUP_DEADLINE_DAYS = 14
# Below this many days, anything still missing is red.
SETUP_RED_DAYS = 7
# Look ahead this far when listing events that still need setup.
SETUP_LOOKAHEAD_DAYS = 28

# After an event: share of expected attendees who uploaded something.
MIN_CONTRIBUTOR_SHARE = 0.03
# After an event: average clips per contributor.
MIN_CLIPS_PER_CONTRIBUTOR = 2.0
# Share of clips that must have cleared rights. Below this is a legal problem, not a usage problem.
MIN_CLEARED_SHARE = 0.98

# Results report goes to the customer within this many days after the event ends.
RESULTS_REPORT_DAYS = 7

# Renewal talk opens this many days before the customer's next season starts.
RENEWAL_WINDOW_DAYS = 120
# If nothing has started this close to the season, it is late.
RENEWAL_LATE_DAYS = 60

# A customer who has not logged in for this long is going quiet.
QUIET_LOGIN_DAYS = 45

# Customer feedback should have an answer within this many days.
FEEDBACK_ANSWER_DAYS = 5
