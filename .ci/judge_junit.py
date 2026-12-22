"""judge_junit.py <out dir> <sol|nosol>: with the solution every task test passes; without it every one fails."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

out, cfg = Path(sys.argv[1]), sys.argv[2]
report = out / "new.xml"
if not report.exists():
    sys.exit(f"no {report}; see {out / 'new.log'}")
cases = list(ET.parse(report).getroot().iter("testcase"))
failed = [c for c in cases if c.find("failure") is not None or c.find("error") is not None]
print(f"{cfg}: {len(cases)} task tests, {len(failed)} failed")
if not cases:
    sys.exit("no task tests in the report")
if cfg == "sol" and failed:
    sys.exit("with the solution, these failed: " + ", ".join(c.get("name", "?") for c in failed))
if cfg == "nosol" and len(failed) != len(cases):
    sys.exit(f"without the solution {len(cases) - len(failed)} task tests still pass")
