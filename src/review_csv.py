import csv
import io


def cell(value):
    if isinstance(value, list):
        value = " | ".join(str(x) for x in value)
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def rows(report):
    header = [
        "mode",
        "review",
        "topic",
        "coverage_percent",
        "competitors",
        "example_urls",
        "target",
    ]
    yield header
    mode = report["mode"]
    if mode == "blueprint" and report.get("targetUrl"):
        mode = "blueprint (target unavailable)"
    for row in report.get("missingSubtopics", []):
        yield [
            mode,
            "Check heading",
            row["representativeHeading"],
            row["coveragePct"],
            row["competitorCoverage"],
            row["sourceUrls"],
            report.get("targetUrl"),
        ]
    for row in report.get("keywordGaps", []):
        yield [
            mode,
            row["status"],
            row["term"],
            row["coveragePct"],
            row["competitorDocFreq"],
            "",
            report.get("targetUrl"),
        ]


def review_csv(report):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerows([cell(v) for v in row] for row in rows(report))
    return stream.getvalue().encode("utf-8-sig")
