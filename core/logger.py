import os
import json
from datetime import datetime

class BugLogger:
    def __init__(self, log_file, auto_fix_file, track_file):
        self.log_file = log_file
        self.auto_fix_file = auto_fix_file
        self.track_file = track_file
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        os.makedirs(os.path.dirname(auto_fix_file), exist_ok=True)
        os.makedirs(os.path.dirname(track_file), exist_ok=True)
        self._init_tracking()

    def _init_tracking(self):
        if not os.path.exists(self.track_file):
            self._write_tracking({"bug_types": {}, "auto_fixes": 0, "bugs": 0})

    def _write_tracking(self, data):
        with open(self.track_file, "w") as f:
            json.dump(data, f)

    def _read_tracking(self):
        with open(self.track_file) as f:
            return json.load(f)

    def log_bug(self, error_message, traceback_str, script, bug_type, auto_fixed=False):
        with open(self.log_file, "a") as f:
            f.write(f"{datetime.now().isoformat()} | BUG | {script} | {bug_type} | {error_message}\n")
            f.write(traceback_str + "\n\n")
        stats = self._read_tracking()
        stats["bugs"] += 1
        stats["bug_types"][bug_type] = stats["bug_types"].get(bug_type, 0) + 1
        self._write_tracking(stats)

    def log_auto_fix(self, error_message, traceback_str, script, bug_type, fix):
        with open(self.auto_fix_file, "a") as f:
            f.write(f"{datetime.now().isoformat()} | FIXED | {script} | {bug_type} | {error_message}\n")
            f.write(f"FIX APPLIED: {fix}\n")
            f.write(traceback_str + "\n\n")
        stats = self._read_tracking()
        stats["auto_fixes"] += 1
        self._write_tracking(stats)

    def get_recent_bugs(self, limit=20):
        if not os.path.exists(self.log_file):
            return []
        with open(self.log_file) as f:
            lines = f.readlines()
        entries = []
        chunk = []
        for line in reversed(lines):
            if line.strip() == "":
                if chunk:
                    entries.append("".join(reversed(chunk)))
                    chunk = []
                if len(entries) >= limit:
                    break
            else:
                chunk.append(line)
        if chunk and len(entries) < limit:
            entries.append("".join(reversed(chunk)))
        return entries

    def get_recent_auto_fixes(self, limit=20):
        if not os.path.exists(self.auto_fix_file):
            return []
        with open(self.auto_fix_file) as f:
            lines = f.readlines()
        entries = []
        chunk = []
        for line in reversed(lines):
            if line.strip() == "":
                if chunk:
                    entries.append("".join(reversed(chunk)))
                    chunk = []
                if len(entries) >= limit:
                    break
            else:
                chunk.append(line)
        if chunk and len(entries) < limit:
            entries.append("".join(reversed(chunk)))
        return entries

    def get_stats(self):
        stats = self._read_tracking()
        return stats