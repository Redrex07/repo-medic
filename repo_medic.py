"""Repo Medic: explain SonarQube issues in simple English and rank the fixes.

No external packages needed. Run `python repo_medic.py --once` for one cycle,
or `python repo_medic.py --loop --interval 900` for the long unattended run.
State is saved after every cycle, so a restart resumes instead of starting over.
"""
import argparse
import base64
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).parent


def safe_path(value):
    """Only allow paths inside the project folder (blocks path traversal)."""
    path = Path(value).resolve()
    if not path.is_relative_to(ROOT.resolve()):
        raise ValueError(f"Path must stay inside the project folder: {value}")
    return str(path)


SEVERITY_WEIGHT = {"BLOCKER": 50, "CRITICAL": 40, "MAJOR": 30, "MINOR": 20, "INFO": 10}

EXPLANATIONS = [
    ("security", "This can let an attacker harm the app or steal data.",
     "Use the safe, standard way of doing this instead of the risky shortcut."),
    ("sql", "User input is going into a database query in an unsafe way.",
     "Use parameterised queries (placeholders) instead of joining strings."),
    ("password", "A password or secret is written directly in the code.",
     "Move it to an environment variable and never commit it to Git."),
    ("duplicate", "The same code is copy-pasted in more than one place.",
     "Move it into one shared function and call that function everywhere."),
    ("complexity", "This function does too many things, so it is hard to read and test.",
     "Split it into smaller functions, each doing one job."),
    ("unused", "This code is never used, so it only confuses readers.",
     "Delete it. Git history keeps it if you ever need it back."),
    ("null", "This value can be empty (null) and crash the program.",
     "Check for null before using the value, or give it a safe default."),
]


def now():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


class Scanner:
    """Reads SonarQube Cloud issues, falling back to a local JSON export."""

    API_URL = "https://sonarcloud.io/api/issues/search"
    DEFAULT_PROJECT_KEY = "Redrex07_repo-medic"
    DEFAULT_ORG = "redrex07"

    def __init__(self, issues_file, token=None, project_key=None, org=None, timeout=20,
                 on_fallback=None):
        self.issues_file = Path(issues_file)
        self.token = token if token is not None else os.environ.get("SONAR_TOKEN")
        self.project_key = project_key or os.environ.get("SONAR_PROJECT_KEY", self.DEFAULT_PROJECT_KEY)
        self.org = org or os.environ.get("SONAR_ORG", self.DEFAULT_ORG)
        self.timeout = timeout
        self.on_fallback = on_fallback

    @staticmethod
    def parse_response(data):
        """Convert the SonarQube issues response into the report's issue shape."""
        issues = data.get("issues", [])
        return [{
            "key": issue.get("key", ""),
            "rule": issue.get("rule", ""),
            "severity": issue.get("severity", "MINOR"),
            "message": issue.get("message", ""),
            "component": issue.get("component", "?"),
            "line": issue.get("line", "?"),
        } for issue in issues]

    def _api_issues(self):
        query = urlencode({"organization": self.org, "componentKeys": self.project_key,
                           "ps": 500})
        credentials = base64.b64encode(f"{self.token}:".encode("utf-8")).decode("ascii")
        request = Request(f"{self.API_URL}?{query}", headers={
            "Authorization": f"Basic {credentials}",
            "Accept": "application/json",
        })
        with urlopen(request, timeout=self.timeout) as response:
            return self.parse_response(json.loads(response.read().decode("utf-8")))

    def _json_issues(self):
        data = json.loads(self.issues_file.read_text(encoding="utf-8"))
        return data.get("issues", data) if isinstance(data, dict) else data

    def scan(self):
        if self.token:
            try:
                return self._api_issues()
            except (HTTPError, URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
                reason = f"SonarQube Cloud API failed ({type(exc).__name__}: {exc}); using JSON fallback"
        else:
            reason = "SONAR_TOKEN is not set; using JSON fallback"
        if self.on_fallback:
            self.on_fallback(reason)
        return self._json_issues()


class Explainer:
    def explain(self, issue):
        text = f"{issue.get('rule', '')} {issue.get('message', '')}".lower()
        for keyword, why, fix in EXPLANATIONS:
            if keyword in text:
                return why, fix
        return ("SonarQube flagged this as a quality problem.",
                "Open the rule link in SonarQube and follow its compliant example.")


class Ranker:
    def rank(self, issues):
        def score(issue):
            effort = int(issue.get("effort_minutes", 30))
            return SEVERITY_WEIGHT.get(issue.get("severity", "MINOR"), 20) - effort / 10
        return sorted(issues, key=score, reverse=True)


class Reporter:
    def __init__(self, output_file, log_file):
        self.output_file = Path(output_file)
        self.log_file = Path(log_file)

    def log(self, message):
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(f"{now()}  {message}\n")

    def write_report(self, ranked, explainer, cycle):
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"# Repo Medic report (cycle {cycle})", "", f"Generated: {now()}", "",
                 f"Total issues: {len(ranked)}", "", "## Top 5 fixes", ""]
        for i, issue in enumerate(ranked[:5], 1):
            why, fix = explainer.explain(issue)
            lines += [f"### {i}. [{issue.get('severity', '?')}] {issue.get('message', '')}",
                      f"- Where: `{issue.get('component', '?')}` line {issue.get('line', '?')}",
                      f"- Why it matters: {why}", f"- How to fix: {fix}", ""]
        lines += ["## All issues", ""]
        for issue in ranked:
            lines.append(f"- [{issue.get('severity', '?')}] {issue.get('message', '')} "
                         f"(`{issue.get('component', '?')}`:{issue.get('line', '?')})")
        self.output_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_state(state_file):
    path = Path(safe_path(state_file))
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"cycle": 0, "started_at": None, "last_cycle_at": None}


def run_cycle(args, state):
    issues_file = safe_path(args.issues)
    output_file = safe_path(args.output)
    log_file = safe_path(args.log)
    state_file = safe_path(args.state)
    reporter = Reporter(output_file, log_file)
    scanner = Scanner(issues_file, on_fallback=reporter.log)
    explainer, ranker = Explainer(), Ranker()
    state["cycle"] += 1
    state["started_at"] = state["started_at"] or now()
    reporter.log(f"cycle {state['cycle']} started (resumed state, started_at={state['started_at']})")
    ranked = ranker.rank(scanner.scan())
    reporter.write_report(ranked, explainer, state["cycle"])
    state["last_cycle_at"] = now()
    Path(state_file).write_text(json.dumps(state, indent=2), encoding="utf-8")
    reporter.log(f"cycle {state['cycle']} done: {len(ranked)} issues, report written")
    print(f"Cycle {state['cycle']} done: {len(ranked)} issues -> {output_file}")
    return state


def main():
    parser = argparse.ArgumentParser(description="Repo Medic agent crew")
    parser.add_argument("--issues", default=str(ROOT / "data" / "sample_issues.json"))
    parser.add_argument("--output", default=str(ROOT / "output" / "report.md"))
    parser.add_argument("--log", default=str(ROOT / "logs" / "run.log"))
    parser.add_argument("--state", default=str(ROOT / "state.json"))
    parser.add_argument("--once", action="store_true", help="run one cycle and exit")
    parser.add_argument("--loop", action="store_true", help="keep cycling (the 6-hour run)")
    parser.add_argument("--interval", type=int, default=900, help="seconds between cycles")
    args = parser.parse_args()
    args.issues = safe_path(args.issues)
    args.output = safe_path(args.output)
    args.log = safe_path(args.log)
    args.state = safe_path(args.state)
    state = load_state(args.state)
    if args.loop:
        while True:
            state = run_cycle(args, state)
            time.sleep(args.interval)
    else:
        run_cycle(args, state)


if __name__ == "__main__":
    main()
