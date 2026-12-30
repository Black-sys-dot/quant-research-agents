"""Writes the final report from the notebook. No AI takes part, so every number is a recorded one.

Usage: report.py MEMORY_FILE FOLDER [STUDY_NUMBER]     (the newest study if no number is given)
"""
import json
import sys
from pathlib import Path

from memory import Memory


def records(memory_file, study=None):
    """Everything one study wrote down. replay.py needs nothing else."""
    memory = Memory(memory_file)
    rows = [dict(row) for row in memory.db.execute("SELECT * FROM studies")]
    chosen = rows[-1] if study is None else next(row for row in rows if row["id"] == study)
    return {"study": chosen | {"config": json.loads(chosen["config"]), "spent": json.loads(chosen["spent"] or "null")},
            "notes": memory.notes(study=chosen["id"])}


def write_report(memory_file, folder, study=None):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    data = records(memory_file, study)
    (folder / "records.json").write_text(json.dumps(data, indent=1))
    (folder / "REPORT.md").write_text(as_text(data))
    return folder / "REPORT.md"


def as_text(data):
    study, config = data["study"], data["study"]["config"]
    notes = {kind: [n for n in data["notes"] if n["kind"] == kind] for kind in
             ("data", "rejected source", "comparison", "understanding", "tool", "problem", "idea", "verdict")}
    verdicts = [n["record"] for n in notes["verdict"]]
    lines = [f"# Study {study['id']}: {study['goal']}", "",
             f"Started {study['started']}. Stopped because: {study['stopped']}", "",
             "This report was written by code from the study's records, not by an AI. `replay.py` recalculates its numbers.", ""]

    lines += ["## Findings", "", "| Idea | Market | Verdict | Better than a simple guess, unseen days | Likely range (90%) | Final test |", "|---|---|---|---|---|---|"]
    for v in verdicts:
        seen, final = v["result"]["results"]["validation"], v["result"]["results"].get("final")
        lines.append(f"| {_cell(v['title'])} | {v['market']} | **{v['verdict']}** | {seen['better_by']:+.2%} | {seen['low']:+.2%} to {seen['high']:+.2%} | "
                     f"{'%+.2f%%' % (100 * final['better_by']) if final else 'stayed locked'} |")
    if not verdicts:
        lines.append("| No idea was tested | | | | | |")
    lines += ["", "\"Supported\" means it survived every check on these days. It is not a promise about the future and not a way to make money.", ""]

    lines += ["## Data", ""]
    for n in notes["data"]:
        r = n["record"]
        source, checks = r["source"], r["checks"]
        where = source.get("dataset") or source.get("symbol") or "made up"
        lines += [f"- **{n['title']}**: {r['instrument']}. Source: {source['provider']} `{where}`"
                  + (f", file `{source['file']}`, version {source['version']}" if source.get("file") else "")
                  + f". {checks.get('rows')} days, {checks.get('first')} to {checks.get('last')}, {checks.get('holes')} holes. "
                  f"Licence: {source.get('licence', 'none needed')}.",
                  f"  - {n['text']}", f"  - SHA-256 `{r['sha256']}`"]
    lines += ["", "Sources it decided against:", ""] + [f"- `{n['title']}`: {n['text']}" for n in notes["rejected source"]] + ([] if notes["rejected source"] else ["- none written down"])
    if notes["comparison"]:
        lines += ["", "Sources compared:", ""] + [f"- {n['title']}: `{n['text']}`" for n in notes["comparison"]]

    lines += ["", "## What the data looks like", ""]
    for n in notes["understanding"]:
        lines += [f"**{n['title']}**", ""] + [f"- Observed: {text}" for text in n["record"]["observed"]] + [f"- Assumed, not proven: {text}" for text in n["record"]["assumed"]] + \
                 ["", "<details><summary>Everything that was measured</summary>", "", "```json", json.dumps(n["record"].get("measured"), indent=1), "```", "</details>", ""]

    lines += ["## New tools", ""]
    for n in notes["tool"]:
        lines += [f"**`{n['title']}`** passed the exam. Missing before: {n['record']['missing']}", "", f"{n['text']}", "", "```python", n["record"]["code"].strip(), "```", ""]
    refused = [n for n in notes["problem"] if n["title"].startswith("tool ")]
    lines += [f"- Refused `{n['title'][5:]}`: {n['text'][:300]}" for n in refused] + ([] if notes["tool"] or refused else ["None."])

    lines += ["", "## Every tested idea", ""]
    for number, v in enumerate(verdicts, 1):
        lines += [f"### {number}. {v['title']}: {v['verdict']}", "",
                  f"- **Question:** {v['objective']}", f"- **Reasoning:** {v['reasoning']}", f"- **Evidence needed:** {v['evidence']}",
                  f"- **Method:** {v['model']} on {', '.join(v['clues'])}, to predict {v['target']} in {v['market']}. {v['method_reason']}",
                  f"- **Rejected if:** less than {v['reject_below']:.2%} better than the simple guess ({v['result']['simple_guess']}) on unseen days",
                  f"- **Value for the effort:** {v['value']} of 10. {v['value_reason']}", f"- **Why this verdict:** {v['reason']}", "",
                  "| Days | Number | Better by | Likely range (90%) | Luck chance |", "|---|---|---|---|---|"]
        lines += [f"| {name} | {r['days']} | {r['better_by']:+.2%} | {r['low']:+.2%} to {r['high']:+.2%} | {r['luck_chance']:.2%} |" for name, r in v["result"]["results"].items()]
        lines += ["", "| Check | Result | Details |", "|---|---|---|"] + [f"| {c['check']} | {c['verdict']} | {_cell(c['says'])} |" for c in v["checks"]]
        o = v["opinion"]
        lines += ["", f"The checker AI said **{o['verdict']}**. Strongest doubt: {o['strongest_doubt']} Other explanation: {o['other_explanation']}", "",
                  "What the model learned:", "", "```", v["result"]["learned"].strip(), "```", ""]
    tested = {v["title"] for v in verdicts}
    lines += [f"- Written down but not tested: {n['title']}" for n in notes["idea"] if n["title"] not in tested]

    lines += ["", "## Budget", "", "| | Used | Limit |", "|---|---|---|"]
    for name, used in (study["spent"] or {}).items():
        lines.append(f"| {name.replace('_', ' ')} | {used} | {config.get(name, '')} |")
    lines.append(f"| experiments | {len(verdicts)} | {config['experiments']} |")
    return "\n".join(lines) + "\n"


def _cell(text):
    return str(text).replace("|", "/").replace("\n", " ")


if __name__ == "__main__":
    print(write_report(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None))
