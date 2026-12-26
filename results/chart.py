"""Recheck the two published runs and regenerate the chart with the standard library."""
import json
import math
from html import escape
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
FILES = ("windows-benchmark.json", "windows-psf-benchmark.json")
DISPLAY = (
    ("argon2id-64m", "Argon2id", "64 MiB   /   3 passes, 4 lanes"),
    ("scrypt-v1", "scrypt", "128 MiB   /   N = 131072, r = 8, p = 1"),
    ("argon2id-19m", "Argon2id", "19 MiB   /   2 passes, 1 lane"),
    ("scrypt-64m", "scrypt", "64 MiB   /   N = 65536, r = 8, p = 2"),
)


def load_run(path):
    run = json.loads(path.read_text(encoding="utf-8-sig"))
    if set(run["summary"]) != set(run["raw"]):
        raise ValueError(f"Missing summary in {path.name}")
    for key, rows in run["raw"].items():
        if len(rows) != run["rounds"] or any(
            r["case"] != key or len(r["elapsed_ns"]) != run["samples_per_round"]
            for r in rows
        ):
            raise ValueError(f"Incomplete data for {key}")
        times = sorted(v / r["batch"] / 1e6 for r in rows for v in r["elapsed_ns"])
        operations = sum(r["batch"] * len(r["elapsed_ns"]) for r in rows)
        recomputed = {
            "median_ms": round(median(times), 7),
            "p95_ms": round(times[math.ceil(len(times) * .95) - 1], 7),
            "mean_cpu_ms": round(sum(r["cpu_ns"] for r in rows) / operations / 1e6, 7),
            "peak_process_mib": max(r["peak_mib"] for r in rows),
        }
        if recomputed != run["summary"][key]:
            raise ValueError(f"Summary differs for {key}")
    return run


def chart(a, b):
    for key in ("profiles", "input_bytes", "salt_bytes", "output_bytes",
                "rounds", "samples_per_round", "warmups_per_process"):
        if a[key] != b[key]:
            raise ValueError(f"Runs use different {key}")
    runs = [a, b]
    colors = ["#0A7267", "#374F8E"]
    largest = max(run["summary"][key]["median_ms"] for key, *_ in DISPLAY for run in runs)
    scale = 462 / largest
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 548" role="img" '
        'aria-labelledby="title note">',
        '<title id="title">Median successful verification time on one Windows computer</title>',
        '<desc id="note">Two Python and OpenSSL builds. The data table lists exact '
        'settings and separate CPU and memory measurements.</desc>',
        '<rect width="1000" height="548" rx="16" fill="#F5F9F8"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]

    def label(x, y, value, size=18, weight=400, color="#163448"):
        lines.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                     f'fill="{color}">{escape(value)}</text>')

    label(32, 44, "How long did one password check take?", 29, 700)
    label(32, 76, "Median elapsed time in milliseconds, measured on the same Windows computer.", 19)
    for n, run in enumerate(runs):
        x = 32 + 460 * n
        lines.append(f'<rect x="{x}" y="101" width="18" height="18" rx="3" fill="{colors[n]}"/>')
        label(x + 27, 116, f"Python {run['python']}  /  OpenSSL {run['openssl'].split()[1]}",
              18, 700, colors[n])
    for row, (key, name, detail) in enumerate(DISPLAY):
        y = 148 + row * 86
        lines.append(f'<path d="M32 {y}H968" stroke="#CDDFDE"/>')
        label(32, y + 34, name, 22, 700)
        label(32, y + 60, detail, 16, 400, "#405B65")
        for index, run in enumerate(runs):
            value = run["summary"][key]["median_ms"]
            length = value * scale
            top = y + 16 + index * 30
            lines.append(f'<rect x="352" y="{top}" width="{length:.3f}" height="20" '
                         f'rx="2" fill="{colors[index]}"/>')
            label(round(364 + length, 2), top + 16, f"{value:,.1f} ms", 17, 700, colors[index])
    n = a["rounds"] * a["samples_per_round"]
    label(32, 522, f"{n} checks per profile per build. Memory labels show the algorithm workspace.",
          18, 400, "#405B65")
    lines.append("</g></svg>")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    content = chart(*(load_run(ROOT / f) for f in FILES))
    (ROOT / "verification-time.svg").write_text(content, encoding="utf-8", newline="\n")
    print("Verified all raw samples and summary values. Rebuilt verification-time.svg.")
