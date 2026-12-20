# Repo Medic

An agent crew that reads a project's SonarQube issues, explains each one in
simple English, and ranks the top 5 fixes. Built for the WeMakeDevs
**Night Shift** hackathon: agents that keep working unattended, with a
timestamped log, and resume after a restart.

## Agents

1. **Scanner** — reads SonarQube issues from the Cloud API, with JSON fallback.
2. **Explainer** — why each issue matters and how to fix it, in simple words.
3. **Ranker** — orders fixes by severity and effort.
4. **Reporter** — writes `output/report.md` and appends to `logs/run.log`.

## SonarQube Cloud setup

Set `SONAR_TOKEN` in your environment to a SonarQube Cloud user token. The
Scanner reads it only from that environment variable; do not put the token in
source files or commit it. The default project settings for this repo are
`SONAR_PROJECT_KEY=Redrex07_repo-medic` and `SONAR_ORG=redrex07`. Override them
with environment variables if your SonarQube Cloud project uses different values.

PowerShell:

```powershell
$env:SONAR_TOKEN = "your-token"
$env:SONAR_PROJECT_KEY = "Redrex07_repo-medic"
$env:SONAR_ORG = "redrex07"
python repo_medic.py --once
```

Bash:

```bash
export SONAR_TOKEN="your-token"
export SONAR_PROJECT_KEY="Redrex07_repo-medic"
export SONAR_ORG="redrex07"
python repo_medic.py --once
```

If the token is absent or the API request fails, Repo Medic logs the reason
and uses the existing JSON issues file instead.

## Run it

```bash
python repo_medic.py --once                 # one cycle
python repo_medic.py --loop --interval 900  # long unattended run, cycle every 15 min
python -m unittest discover tests           # tests
```

No external packages needed (Python 3 standard library only).

## Run the Omega agent

From a directory containing `omega.agent.json`, run:

```bash
omega run --spec omega.agent.json --backend openai --input "Run Repo Medic: scan the configured project and report the highest-priority fixes."
```

Replace the input text with the task or repository context you want Omega to handle.

## Night Shift

The six-hour unattended run uses Repo Medic's loop at a 15-minute interval:

```bash
python repo_medic.py --loop --interval 900
```

Keep the process running for six hours. Each completed cycle saves `state.json`
and appends timestamped entries to `logs/run.log`. If the process stops, start
the same command again to resume from the saved state. Review the timestamped
log afterward as evidence of the run.

## Restart-resume

State is saved to `state.json` after every cycle. Stop the program, start it
again, and it continues from the last cycle instead of starting over. Every
cycle writes timestamped lines to `logs/run.log` — that log is the proof of
the unattended run.

## Roadmap

- [x] Connect the Scanner to the SonarQube Cloud API
- [x] Run the crew on Tirion / Omega
- [ ] Simple web UI: paste a repo link, see the ranked fixes
- [ ] 6-hour unattended run + demo video

## Licence

MIT — see [LICENSE](LICENSE).
