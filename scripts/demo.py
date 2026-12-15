"""Run the checker on the sample files and print the headline numbers."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from resume_ats_checker import check  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data"


def load(name):
    return (DATA / name).read_text(encoding="utf-8")


def main():
    pairs = [
        ("resume-strong.txt", "job-ai-evaluator.txt"),
        ("resume-weak.txt", "job-ai-evaluator.txt"),
        ("resume-strong.txt", "job-assistant-qs.txt"),
    ]
    for resume_name, job_name in pairs:
        report = check(load(resume_name), load(job_name))
        gaps = ", ".join(k.term for k in report.missing[:4]) or "none"
        print(f"{resume_name} vs {job_name}")
        print(f"  score {report.score:.1f} / 100, "
              f"coverage {report.coverage:.0%} "
              f"({len(report.matched)} of {len(report.keywords)} terms)")
        print(f"  top gaps: {gaps}")
    print()
    print("The strong sample resume was written to fit the evaluator "
          "advert, so its score is flattering. The point is the gap "
          "list, not the number.")


if __name__ == "__main__":
    main()
