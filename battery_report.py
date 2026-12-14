"""Generate and parse the Windows battery report (powercfg)."""
import re
import subprocess


def generate_report(path="battery-report.html"):
    """Windows only: writes the powercfg battery report to `path`."""
    subprocess.run(["powercfg", "/batteryreport", "/output", path], check=True)
    return path


def parse_capacity(html):
    """Extract design vs full-charge capacity (mWh) and return battery health %."""
    def grab(label):
        m = re.search(label + r".*?([\d,]+)\s*mWh", html, re.S | re.I)
        return int(m.group(1).replace(",", "")) if m else None

    design = grab("DESIGN CAPACITY")
    full = grab("FULL CHARGE CAPACITY")
    health = round(full / design * 100, 1) if design and full else None
    return {"design_mwh": design, "full_charge_mwh": full, "health_pct": health}
