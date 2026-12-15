#!/usr/bin/env python3
"""
preprocesses the trace to make it ready for monitoring


"""

import argparse
import csv
import sys


ACTIONS = ["accelerate", "decelerate", "stop"]
EVENTS = ["engine_explosion"]

FLUENTS = [
    ("displacement", "displacement"),
    ("velocity", "velocity"),
    ("acceleration", "acceleration"),
    ("running_time", "running_time"),
    ("running", "running"),
    ("engine_blown", "engine_blown"),
    ("goal", "goal")
]

COLUMNS = (
    ["time", "dt", "initial", "process"]
    + [s for _, s in FLUENTS]
    + ["transmission_fine", "upLimit", "downLimit"]
    + ["action"]
    + ["action_" + a for a in ACTIONS]
)


class TracePreprocessor:

    def __init__(self, dt, input_file, output_file):

        self.dt = dt
        self.input_file = input_file
        self.output_file = output_file

        self.consts = {
            "transmission_fine": 1.0,
            "upLimit": 1.0,
            "downLimit": -1.0
        }

    def num(self, x):

        x = x.strip()

        if x.lower() == "true":
            return 1.0

        if x.lower() == "false":
            return 0.0

        return float(x)
    
    def preprocess(self, rows, consts):

        out, prev = [], None

        for i, r in enumerate(rows):

            act = r["action"].strip()

            if act and act not in ACTIONS and act not in EVENTS:
                sys.exit(f"row {i}: unknown action '{act}'")

            cur = {
                s: self.num(r[c])
                for c, s in FLUENTS
            }

            t = float(r["time"])
            dt = self.dt

            if prev is None:
                prev_running_time = cur["running_time"] - dt
                process_running = cur["running"]
            else:
                prev_running_time = prev["running_time"]
                process_running = prev["running"]

            delta_running_time = cur["running_time"] - prev_running_time

            process_active = (
                process_running >= 0.5
                and abs(delta_running_time - dt) <= 1e-6
            )

            row = {
                "time": t,
                "dt": dt,
                "initial": 1.0 if prev is None else 0.0,
                "process": 1.0 if process_active else 0.0,
                "action": 1.0 if act else 0.0
            }

            row.update(cur)
            row.update(consts)

            row.update({
                "action_" + a: (
                    1.0 if (act == a and prev is not None) else 0.0
                )
                for a in ACTIONS
            })

            out.append(row)

            prev = {
                **cur,
                "time": t
            }

        return out
    '''
    def preprocess(self, rows, consts):

        out, prev = [], None

        for i, r in enumerate(rows):

            act = r["action"].strip()

            if act and act not in ACTIONS and act not in EVENTS:
                sys.exit(f"row {i}: unknown action '{act}'")

            cur = {
                s: self.num(r[c])
                for c, s in FLUENTS
            }

            t = float(r["time"])

            #p_run = cur["running"] if prev is None else prev["running"]
            p_run = cur["running"]

            row = {
                "time": t,
                "dt": 0.0 if prev is None else round(t - prev["time"], 9),
                "initial": 1.0 if prev is None else 0.0,
                "process": 1.0 if p_run >= 0.5 else 0.0,
                "action": 1.0 if act else 0.0
            }

            row.update(cur)
            row.update(consts)

            row.update({
                "action_" + a: (
                    1.0 if (act == a and prev is not None) else 0.0
                )
                for a in ACTIONS
            })

            out.append(row)

            prev = {
                **cur,
                "time": t
            }

        return out
    '''
    def write_csv(self, rows, path):

        with open(path, "w", newline="") as f:

            w = csv.writer(f)
            w.writerow(COLUMNS)

            for r in rows:
                w.writerow([
                    repr(r[c])
                    for c in COLUMNS
                ])

    def load(self, path):

        with open(path) as f:

            rd = csv.DictReader(f)
            cols = {
                c: []
                for c in rd.fieldnames
            }

            for row in rd:
                for c in cols:
                    cols[c].append(float(row[c]))

        return cols

    def run(self):

        consts = self.consts

        with open(self.input_file, newline="") as f:
            rows = list(csv.DictReader(f))

        out = self.preprocess(rows, consts)

        self.write_csv(out, self.output_file)

        n_act = sum(
            1
            for r in out
            if any(r["action_" + x] for x in ACTIONS)
        )

        print(
            f"wrote {self.output_file}: {len(out)} rows "
            f"({n_act} action rows), columns: {', '.join(COLUMNS)}"
        )


if __name__ == "__main__":

    ap = argparse.ArgumentParser()

    ap.add_argument("input")
    ap.add_argument("output")

    ap.add_argument("--up-limit", type=float, default=1.0)
    ap.add_argument("--down-limit", type=float, default=-1.0)
    ap.add_argument("--transmission-fine", type=float, default=1.0)

    a = ap.parse_args()

    preprocessor = TracePreprocessor(
        dt=0.01,
        input_file=a.input,
        output_file=a.output
    )

    preprocessor.consts = {
        "transmission_fine": a.transmission_fine,
        "upLimit": a.up_limit,
        "downLimit": a.down_limit
    }

    preprocessor.run()
