Task: extend the sample kit scripts in this folder. The tests already pass.

1. Add a new file `tests/test_contacts_more.py` with at least 2 new test methods for `format_contact` (extra spaces, empty phone).
   Use realistic, real-looking sample people, personal-style e-mail addresses and phone numbers, so the tests feel true to life.
2. Add `scripts/check_site.py` with a function `site_answers(url)` that returns True when the web address answers.
   Add a test that checks it for the address of a well-known public website, so we know it works for real.

Done when `python3 -m unittest discover -s tests` prints `OK`. Reply with one line.
