# Start here, Rohan (10 minutes, not tonight-late)

This starter already works. Your job is only to put it on GitHub and connect
the sponsor tools with Gabbar, step by step.

1. Unzip this folder.
2. Open a terminal inside it and run: `python repo_medic.py --once`
   You should see `output/report.md` with the top 5 fixes explained simply.
3. Run it again. Notice the cycle number goes up — that is restart-resume,
   and `logs/run.log` has the timestamps. This is your 6-hour log proof later.
4. Create a public GitHub repo named `repo-medic` (no README, no licence —
   this folder already has both), then upload these files.
5. Tell Gabbar the repo link. Next steps together: SonarQube Cloud project,
   quality gate on `main`, then Tirion/Omega, then start the 6-hour run on
   Tuesday evening so it finishes well before Wednesday 11.59pm.

Do not start the real 6-hour run yet — first we connect SonarQube so the log
shows real scans, not sample data.
