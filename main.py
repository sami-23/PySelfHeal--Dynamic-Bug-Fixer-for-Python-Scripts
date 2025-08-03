import os
import sys
import traceback
import importlib
import time
from flask import Flask, render_template, jsonify
from core.logger import BugLogger
from core.self_heal import SelfHealer
from core.github_integrator import GitHubIntegrator

LOG_FILE = "logs/bugs.log"
AUTO_FIXES_FILE = "logs/auto_fixes.log"
TRACK_FILE = "logs/track.json"

bug_logger = BugLogger(LOG_FILE, AUTO_FIXES_FILE, TRACK_FILE)
self_healer = SelfHealer(bug_logger)
github = GitHubIntegrator(os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPO"))

def run_and_monitor(script_path: str):
    abs_path = os.path.abspath(script_path)
    spec = importlib.util.spec_from_file_location("target_script", abs_path)
    mod = importlib.util.module_from_spec(spec)

    try:
        sys.modules["target_script"] = mod
        spec.loader.exec_module(mod)
    except Exception as e:
        tb = traceback.format_exc()
        bug_type, fix = self_healer.analyze_and_suggest(e, tb, abs_path)
        bug_logger.log_bug(str(e), tb, script_path, bug_type, fix is not None)
        if fix:
            if self_healer.apply_fix(abs_path, fix):
                bug_logger.log_auto_fix(str(e), tb, script_path, bug_type, fix)
                github.commit_fix(fix, abs_path, "Auto-fix applied by PySelfHeal")
        else:
            print(f"No auto-fix available for error: {e}")

# Flask Dashboard
app = Flask(__name__)

@app.route('/')
def index():
    entries = bug_logger.get_recent_bugs()
    fixes = bug_logger.get_recent_auto_fixes()
    stats = bug_logger.get_stats()
    return render_template('dashboard.html', entries=entries, fixes=fixes, stats=stats)

@app.route('/api/bugs')
def api_bugs():
    return jsonify(bug_logger.get_recent_bugs())

@app.route('/api/auto-fixes')
def api_fixes():
    return jsonify(bug_logger.get_recent_auto_fixes())

@app.route('/api/stats')
def api_stats():
    return jsonify(bug_logger.get_stats())

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].endswith(".py"):
        script_to_run = sys.argv[1]
        run_and_monitor(script_to_run)
    else:
        app.run(debug=True)