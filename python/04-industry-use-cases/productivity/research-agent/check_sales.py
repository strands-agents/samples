"""Check the research agent's weekly sales example without a model or credentials."""

import csv
from collections import Counter
from io import StringIO


def summarize(export):
    """Count each sale once, rejecting conflicting versions of the same sale."""
    sales = {}
    weekly = Counter()
    missing_region = []
    for row in csv.DictReader(StringIO(export)):
        sale_id = row["sale_id"]
        if sale_id in sales:
            if sales[sale_id] != row:
                raise ValueError(f"Conflicting rows for {sale_id}")
            continue
        sales[sale_id] = row
        weekly[row["week"]] += int(row["units"])
        if not row["region"].strip():
            missing_region.append(sale_id)
    return len(sales), dict(weekly), missing_region


def sales_csv(last_id):
    """Build a synthetic export for the chart prompt."""
    # Only the last ID changes. Equal quantities alone do not indicate a duplicate.
    rows = ["sale_id,week,region,units"]
    for i in range(1, 12):
        week = 1 if i <= 6 else 2
        region = "" if i == 7 else "South"
        rows.append(f"A{i:02d},{week},{region},10")

    return "\n".join(rows + [f"{last_id},1,South,10"])


if __name__ == "__main__":
    for last_id, count, total in [("A03", 11, 110), ("A12", 12, 120)]:
        export = sales_csv(last_id)
        kept, weekly, missing = summarize(export)
        assert kept == count
        assert sum(weekly.values()) == total
        assert weekly == {"1": total - 50, "2": 50}
        assert missing == ["A07"]
        print(f"{last_id}: {kept} sales, {total} units, weekly {weekly}, missing region {missing}")
