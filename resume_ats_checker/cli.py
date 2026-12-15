"""Command line interface.

Exit codes: 0 when the check ran (and, with --min-score, the score met
the bar), 1 when the score fell below --min-score, 2 on bad input.
"""

import argparse
import json
import sys
from pathlib import Path

from .analyze import check, extract_keywords
from .report import keywords_text, to_json, to_markdown, to_text


def _read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        raise SystemExit(f"error: no such file: {path}")
    except UnicodeDecodeError:
        raise SystemExit(
            f"error: {path} is not plain text. Save the resume as .txt or "
            ".md first, or copy the text out of the PDF or Word file."
        )


def _emit(text, out_path):
    if out_path:
        Path(out_path).write_text(text, encoding="utf-8")
        print(f"wrote {out_path}")
    else:
        print(text, end="")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="resume-ats-checker",
        description=(
            "Compare a resume against a job advert: keyword coverage, "
            "missing terms, sections, evidence and formatting basics."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="score one resume against one advert")
    p_check.add_argument("resume", help="resume as .txt or .md")
    p_check.add_argument("job", help="job advert as .txt or .md")
    p_check.add_argument("--format", choices=("text", "markdown", "json"),
                         default="text")
    p_check.add_argument("--out", help="write the report to this file")
    p_check.add_argument("--min-score", type=float, default=None,
                         help="exit 1 if the score is below this")

    p_keywords = sub.add_parser("keywords", help="list what an advert asks for")
    p_keywords.add_argument("job", help="job advert as .txt or .md")
    p_keywords.add_argument("--format", choices=("text", "json"), default="text")

    p_rank = sub.add_parser(
        "rank", help="score several resumes against one advert, best first")
    p_rank.add_argument("job", help="job advert as .txt or .md")
    p_rank.add_argument("resumes", nargs="+", help="resumes as .txt or .md")
    p_rank.add_argument("--format", choices=("text", "json"), default="text")

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "check":
            report = check(_read(args.resume), _read(args.job))
            if args.format == "json":
                text = to_json(report)
            elif args.format == "markdown":
                text = to_markdown(report, Path(args.resume).name,
                                   Path(args.job).name)
            else:
                text = to_text(report, Path(args.resume).name,
                               Path(args.job).name)
            _emit(text, args.out)
            if args.min_score is not None and report.score < args.min_score:
                print(f"score {report.score:.1f} is below {args.min_score:g}",
                      file=sys.stderr)
                return 1
            return 0

        if args.command == "keywords":
            keywords = extract_keywords(_read(args.job))
            if args.format == "json":
                print(json.dumps([k.to_dict() for k in keywords], indent=2))
            else:
                print(keywords_text(keywords, Path(args.job).name), end="")
            return 0

        if args.command == "rank":
            job_text = _read(args.job)
            rows = []
            for path in args.resumes:
                report = check(_read(path), job_text)
                rows.append((report.score, Path(path).name, report))
            rows.sort(key=lambda row: -row[0])
            if args.format == "json":
                print(json.dumps(
                    [{"resume": name, "score": round(score, 1),
                      "coverage": round(report.coverage, 3),
                      "missing": [k.term for k in report.missing[:6]]}
                     for score, name, report in rows], indent=2))
            else:
                print(f"Ranking against {Path(args.job).name}, best first:")
                for rank, (score, name, report) in enumerate(rows, 1):
                    missing = ", ".join(k.term for k in report.missing[:4])
                    print(f"  {rank}. {name}: {score:.1f} / 100 "
                          f"(coverage {report.coverage:.0%})")
                    if missing:
                        print(f"     top gaps: {missing}")
            return 0
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
