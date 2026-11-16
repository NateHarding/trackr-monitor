# Trackr UK internship email monitor

Checks the UK Finance and UK Tech **summer internship** feeds hourly on GitHub
Actions. No paid AI API or Python packages are needed. Defaults to the 2027 season.

## Activate hosting

1. Create a **private GitHub repository**. Upload the **contents of this folder**
   to its root, including `.github/workflows/monitor.yml`. Do not upload the parent
   House Price Predictor folder. Git command-line upload preserves hidden folders.
2. In Google Account settings, enable 2-Step Verification and create a dedicated
   [app password](https://myaccount.google.com/apppasswords).
   Use that password, not your normal Google password. Some managed/secured
   accounts do not offer app passwords; see
   [Google's guidance](https://support.google.com/accounts/answer/185833).
3. In the repository, go to **Settings → Secrets and variables → Actions**.
   Add repository secrets:
   - `GMAIL_ADDRESS`: the Gmail address sending your alerts.
   - `GMAIL_APP_PASSWORD`: the app password.
   - `ALERT_EMAIL`: optional destination; defaults to the sending address.
   Never paste these credentials into chat or commit them to the repository.
4. Under **Actions → Trackr internship alerts → Run workflow**, select the test
   email option and run it. Check your inbox/spam and confirm the run turns green.
   This also creates the baseline. Existing openings are remembered without an
   initial flood of alerts. Subsequent checks email newly open listings.
5. Scheduled runs happen at minute 17 each hour, even with your PC off. The workflow
   must be on the default branch. GitHub schedules are best effort and may be delayed.
   Enable GitHub Actions failure notifications in your GitHub notification settings.

The workflow commits `state.json` back to the repository. Allow GitHub Actions
write access if organization or branch rules block it. Keep this file: deleting
it resets the baseline. The repository contains your alert history; keep it private.

## Behaviour and limitations

- Uses the same public `/programmes` feed and date rules as Trackr's tables:
  opening date on/before today and no closing date before today. Dates use UTC.
- Detects both newly added open listings and existing future listings becoming open.
  Missing opening dates are treated as not open, matching Trackr.
- Records IDs per sector and season; a role already alerted does not alert again
  if it disappears and reappears or reopens with the same ID. Separate Trackr IDs
  are separate listings, even if the job titles match.
- Matches Trackr's UK categories; some entries may describe overseas locations
  available to UK applicants. Check each listing's details before applying.
- Failed fetches or emails leave history unchanged and fail the workflow. The next
  successful run retries. There is a small duplicate-email risk if SMTP accepts
  delivery but saving/pushing history fails. A failed history push needs attention.
- Trackr may change its public feed. This is not an official integration, and
  access has only been verified against the current public endpoint.
- Set repository Actions variable `TRACKR_SEASON` to the next season when Trackr
  rolls over. A new season starts a fresh baseline. No automatic rollover.
- A scheduled check can miss a listing that opens and closes between checks.

## Local verification

```powershell
cd trackr-monitor
python -m unittest -v
python monitor.py --dry-run
```

Preview fetches both live feeds and prints counts without sending or saving.
For local email runs, supply the same three named environment variables and run
`python monitor.py`; `python monitor.py --test-email` tests delivery alone.

To stop hosted monitoring, disable the workflow in GitHub Actions. Revoke the
dedicated app password in your Google Account if you no longer need it.
