# Trackr UK Internship Monitor

A Python script that checks Trackr’s UK Finance and UK Tech summer internship listings every hour and emails me when applications open.

I built this while applying for summer internships across both sectors. I wanted to keep up with new opportunities without repeatedly checking two tables or keeping a separate calendar of opening dates.

## What triggers an alert?

A role can appear on Trackr weeks before applications open. If the monitor only looked for new listings, it would miss the day that role actually opened.

For example, if a company lists an internship on 10 September with an opening date of 1 October, the monitor waits until the first successful check on or after 1 October to send an alert, provided applications are still open. A role added while applications are already open also triggers an alert.

## How it works

1. **Fetch the listings.** GitHub Actions runs `monitor.py` hourly, even when my computer is off. The script reads both sectors from Trackr’s public `/programmes` feed.
2. **Check the dates.** A role counts as open if its opening date is today or earlier and its closing date is today, later or unspecified. The script uses UTC and skips roles with no opening date.
3. **Compare listing IDs.** On the first run, the monitor records everything already open without emailing a backlog. On later runs, it checks each open role against the IDs saved for that sector and season.
4. **Send the alert.** The script emails new openings through Gmail using SMTP. The workflow then commits the updated history to `state.json` so the next run knows which roles it has already seen.

The project uses only the Python standard library. Keeping the history in a small JSON file means it can run without a separate database.

## Reliability and limitations

- If a fetch or email fails, the history stays unchanged so the next run can retry. If an email succeeds but the history fails to save, the alert may be repeated.
- A role that reopens under the same Trackr ID won’t trigger another alert that season. A new ID counts as a separate listing.
- Scheduled checks can be delayed, and a role that opens and closes between checks can be missed.
- This is an unofficial integration. It depends on Trackr’s public feed and uses Trackr’s UK categories, which can include overseas roles.

The default season is **2027**. Changing `TRACKR_SEASON` starts a fresh history for the new season.

