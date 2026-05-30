"""
Zomato Restaurant EDA pipeline.

The project uses a compact public Zomato restaurant sample and keeps the
pipeline dependency-light so it can run on a clean Python installation.
"""

from __future__ import annotations

import csv
import html
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "Zomato-data.csv"
PROCESSED_PATH = PROJECT_ROOT / "data" / "processed" / "zomato_restaurants_cleaned.csv"
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
DASHBOARD_PATH = PROJECT_ROOT / "dashboard" / "index.html"
SUMMARY_PATH = PROJECT_ROOT / "docs" / "executive_summary.md"

PALETTE = {
    "red": "#e23744",
    "ink": "#202124",
    "muted": "#6b7280",
    "line": "#deded8",
    "paper": "#ffffff",
    "band": "#f7f7f5",
    "teal": "#008b8b",
    "gold": "#f5a623",
    "blue": "#3867d6",
    "green": "#2f9e44",
}


def clean_text(value: str | None, default: str = "") -> str:
    if value is None:
        return default
    value = " ".join(str(value).strip().split())
    return value if value else default


def parse_rating(value: str) -> float | None:
    value = clean_text(value)
    if not value:
        return None
    value = value.split("/")[0].strip()
    try:
        return round(float(value), 1)
    except ValueError:
        return None


def parse_int(value: str) -> int | None:
    value = clean_text(value).replace(",", "")
    try:
        return int(value)
    except ValueError:
        return None


def yes_no(value: str) -> str:
    value = clean_text(value).title()
    return value if value in {"Yes", "No"} else "Unknown"


def rating_band(rate: float | None) -> str:
    if rate is None:
        return "Unknown"
    if rate >= 4.2:
        return "Excellent"
    if rate >= 3.8:
        return "Good"
    if rate >= 3.3:
        return "Average"
    return "Needs Improvement"


def cost_band(cost: int | None) -> str:
    if cost is None:
        return "Unknown"
    if cost <= 200:
        return "Budget"
    if cost <= 600:
        return "Mid Range"
    return "Premium"


def read_rows() -> list[dict[str, str]]:
    with RAW_PATH.open("r", encoding="utf-8-sig", newline="") as csv_file:
        return list(csv.DictReader(csv_file))


def clean_rows(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    cleaned: list[dict[str, object]] = []
    seen: set[tuple[str, str]] = set()

    for row in rows:
        name = clean_text(row.get("name"))
        restaurant_type = clean_text(row.get("listed_in(type)"), "Unknown").title()
        key = (name.lower(), restaurant_type.lower())
        if not name or key in seen:
            continue
        seen.add(key)

        rate = parse_rating(row.get("rate", ""))
        votes = parse_int(row.get("votes", "")) or 0
        cost = parse_int(row.get("approx_cost(for two people)", ""))

        cleaned.append(
            {
                "name": name,
                "online_order": yes_no(row.get("online_order", "")),
                "book_table": yes_no(row.get("book_table", "")),
                "rate": rate if rate is not None else "",
                "votes": votes,
                "approx_cost_for_two": cost if cost is not None else "",
                "listed_in_type": restaurant_type,
                "rating_band": rating_band(rate),
                "cost_band": cost_band(cost),
                "highly_voted": "Yes" if votes >= 300 else "No",
                "engagement_score": round((rate or 0) * math.log1p(votes), 2),
            }
        )

    return cleaned


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def counter_table(counter: Counter, label: str, value: str) -> list[dict[str, object]]:
    total = sum(counter.values())
    return [
        {
            label: key,
            value: count,
            "share_pct": round(count / total * 100, 2) if total else 0,
        }
        for key, count in counter.most_common()
    ]


def pearson(xs: list[float], ys: list[float]) -> float:
    if len(xs) != len(ys) or len(xs) < 2:
        return 0.0
    x_mean = mean(xs)
    y_mean = mean(ys)
    numerator = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys))
    denominator_x = math.sqrt(sum((x - x_mean) ** 2 for x in xs))
    denominator_y = math.sqrt(sum((y - y_mean) ** 2 for y in ys))
    if denominator_x == 0 or denominator_y == 0:
        return 0.0
    return round(numerator / (denominator_x * denominator_y), 3)


def build_tables(rows: list[dict[str, object]]) -> tuple[dict[str, object], dict[str, list[dict[str, object]]]]:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    ratings = [float(row["rate"]) for row in rows if row["rate"] != ""]
    costs = [int(row["approx_cost_for_two"]) for row in rows if row["approx_cost_for_two"] != ""]
    votes = [int(row["votes"]) for row in rows]

    highest = max(rows, key=lambda row: (float(row["rate"] or 0), int(row["votes"])))
    lowest = min([row for row in rows if row["rate"] != ""], key=lambda row: (float(row["rate"]), -int(row["votes"])))
    most_voted = max(rows, key=lambda row: int(row["votes"]))

    online_counts = Counter(row["online_order"] for row in rows)
    table_counts = Counter(row["book_table"] for row in rows)
    type_counts = Counter(row["listed_in_type"] for row in rows)
    cost_band_counts = Counter(row["cost_band"] for row in rows)
    rating_band_counts = Counter(row["rating_band"] for row in rows)

    kpis = {
        "total_restaurants": len(rows),
        "average_rating": round(mean(ratings), 2),
        "median_rating": round(median(ratings), 2),
        "average_cost_for_two": round(mean(costs), 2),
        "median_cost_for_two": round(median(costs), 2),
        "total_votes": sum(votes),
        "restaurants_with_online_order": online_counts["Yes"],
        "restaurants_without_online_order": online_counts["No"],
        "restaurants_with_table_booking": table_counts["Yes"],
        "restaurants_without_table_booking": table_counts["No"],
        "highest_rated_restaurant": highest["name"],
        "highest_rating": highest["rate"],
        "lowest_rated_restaurant": lowest["name"],
        "lowest_rating": lowest["rate"],
        "most_voted_restaurant": most_voted["name"],
        "most_votes": most_voted["votes"],
        "most_common_restaurant_type": type_counts.most_common(1)[0][0],
        "most_common_cost_band": cost_band_counts.most_common(1)[0][0],
    }

    write_csv(TABLES_DIR / "kpis.csv", [{"metric": key, "value": value} for key, value in kpis.items()])

    tables: dict[str, list[dict[str, object]]] = {}
    tables["online_order_distribution"] = counter_table(online_counts, "online_order", "restaurants")
    tables["table_booking_distribution"] = counter_table(table_counts, "book_table", "restaurants")
    tables["restaurant_type_distribution"] = counter_table(type_counts, "restaurant_type", "restaurants")
    tables["cost_band_distribution"] = counter_table(cost_band_counts, "cost_band", "restaurants")
    tables["rating_band_distribution"] = counter_table(rating_band_counts, "rating_band", "restaurants")

    for name, table in tables.items():
        write_csv(TABLES_DIR / f"{name}.csv", table)

    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        grouped[str(row["listed_in_type"])].append(row)

    type_summary = []
    for restaurant_type, type_rows in sorted(grouped.items()):
        type_ratings = [float(row["rate"]) for row in type_rows if row["rate"] != ""]
        type_costs = [int(row["approx_cost_for_two"]) for row in type_rows if row["approx_cost_for_two"] != ""]
        type_summary.append(
            {
                "restaurant_type": restaurant_type,
                "restaurants": len(type_rows),
                "average_rating": round(mean(type_ratings), 2) if type_ratings else 0,
                "average_cost_for_two": round(mean(type_costs), 2) if type_costs else 0,
                "total_votes": sum(int(row["votes"]) for row in type_rows),
                "online_order_yes": sum(1 for row in type_rows if row["online_order"] == "Yes"),
            }
        )
    tables["restaurant_type_summary"] = sorted(type_summary, key=lambda row: row["restaurants"], reverse=True)
    write_csv(TABLES_DIR / "restaurant_type_summary.csv", tables["restaurant_type_summary"])

    top_restaurants = sorted(
        rows,
        key=lambda row: (float(row["rate"] or 0), int(row["votes"])),
        reverse=True,
    )[:10]
    tables["top_rated_restaurants"] = [
        {
            "name": row["name"],
            "rate": row["rate"],
            "votes": row["votes"],
            "approx_cost_for_two": row["approx_cost_for_two"],
            "listed_in_type": row["listed_in_type"],
            "online_order": row["online_order"],
        }
        for row in top_restaurants
    ]
    write_csv(TABLES_DIR / "top_rated_restaurants.csv", tables["top_rated_restaurants"])

    numeric = {
        "rate": [float(row["rate"]) for row in rows if row["rate"] != "" and row["approx_cost_for_two"] != ""],
        "votes": [float(row["votes"]) for row in rows if row["rate"] != "" and row["approx_cost_for_two"] != ""],
        "cost_for_two": [
            float(row["approx_cost_for_two"])
            for row in rows
            if row["rate"] != "" and row["approx_cost_for_two"] != ""
        ],
    }
    corr_rows = []
    for left in numeric:
        for right in numeric:
            corr_rows.append({"metric_1": left, "metric_2": right, "correlation": pearson(numeric[left], numeric[right])})
    tables["correlation_matrix"] = corr_rows
    write_csv(TABLES_DIR / "correlation_matrix.csv", corr_rows)

    return kpis, tables


def svg_header(width: int, height: int, title: str, subtitle: str = "") -> list[str]:
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">',
        "<style>",
        "text{font-family:Inter,Segoe UI,Arial,sans-serif;fill:#202124;letter-spacing:0}",
        ".title{font-size:21px;font-weight:800}",
        ".subtitle{font-size:12px;fill:#6b7280}",
        ".label{font-size:12px}",
        ".small{font-size:11px;fill:#6b7280}",
        ".value{font-size:12px;font-weight:750}",
        "</style>",
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="28" y="32" class="title">{html.escape(title)}</text>',
    ]
    if subtitle:
        lines.append(f'<text x="28" y="53" class="subtitle">{html.escape(subtitle)}</text>')
    return lines


def save_svg(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def horizontal_bar_chart(path: Path, rows: list[dict[str, object]], label_key: str, value_key: str, title: str, subtitle: str, color: str) -> None:
    width = 900
    top = 82
    left = 210
    chart_width = 570
    row_height = 42
    height = top + len(rows) * row_height + 38
    max_value = max(float(row[value_key]) for row in rows) if rows else 1
    lines = svg_header(width, height, title, subtitle)
    for index, row in enumerate(rows):
        y = top + index * row_height
        value = float(row[value_key])
        label = html.escape(str(row[label_key]))
        bar_width = max(2, value / max_value * chart_width)
        lines.append(f'<text x="28" y="{y + 18}" class="label">{label}</text>')
        lines.append(f'<rect x="{left}" y="{y}" width="{chart_width}" height="22" rx="4" fill="#eeeeea"/>')
        lines.append(f'<rect x="{left}" y="{y}" width="{bar_width:.1f}" height="22" rx="4" fill="{color}"/>')
        lines.append(f'<text x="{left + bar_width + 10:.1f}" y="{y + 16}" class="value">{int(value):,}</text>')
    lines.append("</svg>")
    save_svg(path, lines)


def grouped_service_chart(path: Path, online_rows: list[dict[str, object]], table_rows: list[dict[str, object]]) -> None:
    width, height = 780, 360
    lines = svg_header(width, height, "Service availability", "Online ordering is more common than table booking in this sample.")
    groups = [
        ("Online Order", {row["online_order"]: row["restaurants"] for row in online_rows}),
        ("Table Booking", {row["book_table"]: row["restaurants"] for row in table_rows}),
    ]
    max_value = 148
    x0 = 110
    for group_index, (label, values) in enumerate(groups):
        base_x = x0 + group_index * 315
        lines.append(f'<text x="{base_x + 70}" y="300" class="label" text-anchor="middle">{label}</text>')
        for index, option in enumerate(("Yes", "No")):
            value = int(values.get(option, 0))
            bar_height = value / max_value * 190
            x = base_x + index * 90
            y = 260 - bar_height
            color = PALETTE["green"] if option == "Yes" else PALETTE["red"]
            lines.append(f'<rect x="{x}" y="{y:.1f}" width="58" height="{bar_height:.1f}" rx="5" fill="{color}"/>')
            lines.append(f'<text x="{x + 29}" y="{y - 10:.1f}" class="value" text-anchor="middle">{value}</text>')
            lines.append(f'<text x="{x + 29}" y="282" class="small" text-anchor="middle">{option}</text>')
    lines.append("</svg>")
    save_svg(path, lines)


def histogram(path: Path, values: list[int], title: str, subtitle: str, bins: list[tuple[int, int]], color: str) -> None:
    width, height = 850, 390
    left, top, bottom = 82, 82, 60
    chart_width = 720
    chart_height = height - top - bottom
    counts = []
    for low, high in bins:
        counts.append(sum(1 for value in values if low <= value <= high))
    max_count = max(counts) if counts else 1
    bar_gap = 14
    bar_width = (chart_width - bar_gap * (len(bins) - 1)) / len(bins)
    lines = svg_header(width, height, title, subtitle)
    for i in range(6):
        count = round(max_count / 5 * i)
        y = top + chart_height - count / max_count * chart_height
        lines.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + chart_width}" y2="{y:.1f}" stroke="#ececea"/>')
        lines.append(f'<text x="36" y="{y + 4:.1f}" class="small">{count}</text>')
    for index, ((low, high), count) in enumerate(zip(bins, counts)):
        x = left + index * (bar_width + bar_gap)
        bar_height = count / max_count * chart_height
        y = top + chart_height - bar_height
        lines.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" height="{bar_height:.1f}" rx="4" fill="{color}"/>')
        lines.append(f'<text x="{x + bar_width / 2:.1f}" y="{y - 8:.1f}" class="value" text-anchor="middle">{count}</text>')
        lines.append(f'<text x="{x + bar_width / 2:.1f}" y="{height - 26}" class="small" text-anchor="middle">{low}-{high}</text>')
    lines.append("</svg>")
    save_svg(path, lines)


def scatter(path: Path, rows: list[dict[str, object]]) -> None:
    width, height = 850, 460
    left, right, top, bottom = 76, 36, 82, 58
    chart_width = width - left - right
    chart_height = height - top - bottom
    values = [
        (float(row["rate"]), float(row["approx_cost_for_two"]), str(row["listed_in_type"]))
        for row in rows
        if row["rate"] != "" and row["approx_cost_for_two"] != ""
    ]
    min_cost, max_cost = min(cost for _, cost, _ in values), max(cost for _, cost, _ in values)
    min_rate, max_rate = 2.5, 4.8
    colors = {"Dining": PALETTE["red"], "Cafes": PALETTE["teal"], "Buffet": PALETTE["gold"], "Other": PALETTE["blue"]}
    lines = svg_header(width, height, "Rating vs cost for two", "Most restaurants cluster between Rs. 200 and Rs. 600.")
    for i in range(6):
        y = top + chart_height - i / 5 * chart_height
        rate = min_rate + i / 5 * (max_rate - min_rate)
        lines.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}" stroke="#ececea"/>')
        lines.append(f'<text x="28" y="{y + 4:.1f}" class="small">{rate:.1f}</text>')
    for rate, cost, restaurant_type in values:
        x = left + (cost - min_cost) / (max_cost - min_cost) * chart_width
        y = top + chart_height - (rate - min_rate) / (max_rate - min_rate) * chart_height
        lines.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.4" fill="{colors.get(restaurant_type, PALETTE["blue"])}" opacity="0.72"/>')
    for cost in (100, 300, 600, 950):
        x = left + (cost - min_cost) / (max_cost - min_cost) * chart_width
        lines.append(f'<text x="{x:.1f}" y="{height - 24}" class="small" text-anchor="middle">{cost}</text>')
    lines.append("</svg>")
    save_svg(path, lines)


def build_charts(rows: list[dict[str, object]], tables: dict[str, list[dict[str, object]]]) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    grouped_service_chart(
        FIGURES_DIR / "service_availability.svg",
        tables["online_order_distribution"],
        tables["table_booking_distribution"],
    )
    horizontal_bar_chart(
        FIGURES_DIR / "restaurant_type_distribution.svg",
        tables["restaurant_type_distribution"],
        "restaurant_type",
        "restaurants",
        "Restaurant type distribution",
        "Dining dominates the 148-restaurant sample.",
        PALETTE["red"],
    )
    horizontal_bar_chart(
        FIGURES_DIR / "rating_band_distribution.svg",
        tables["rating_band_distribution"],
        "rating_band",
        "restaurants",
        "Rating band distribution",
        "Most restaurants sit in average to good satisfaction bands.",
        PALETTE["teal"],
    )
    costs = [int(row["approx_cost_for_two"]) for row in rows if row["approx_cost_for_two"] != ""]
    histogram(
        FIGURES_DIR / "price_distribution.svg",
        costs,
        "Price distribution",
        "Approximate cost for two, grouped into practical price ranges.",
        [(0, 200), (201, 400), (401, 600), (601, 800), (801, 1000)],
        PALETTE["gold"],
    )
    scatter(FIGURES_DIR / "rating_vs_cost.svg", rows)
    horizontal_bar_chart(
        FIGURES_DIR / "top_rated_restaurants.svg",
        tables["top_rated_restaurants"][:8],
        "name",
        "votes",
        "Top rated restaurants by vote support",
        "Sorted by rating first, then vote count.",
        PALETTE["blue"],
    )


def markdown_table(rows: list[dict[str, object]], columns: list[str]) -> str:
    header = "| " + " | ".join(columns) + " |"
    sep = "| " + " | ".join("---" for _ in columns) + " |"
    body = ["| " + " | ".join(str(row.get(col, "")) for col in columns) + " |" for row in rows]
    return "\n".join([header, sep, *body])


def build_summary(kpis: dict[str, object], tables: dict[str, list[dict[str, object]]]) -> None:
    SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    summary = f"""# Executive Summary

## Objective

Analyze a public Zomato restaurant sample to understand pricing, ratings, votes, restaurant types, online ordering, and table booking availability.

## Key Metrics

- Restaurants analyzed: **{kpis["total_restaurants"]}**
- Average rating: **{kpis["average_rating"]} / 5**
- Median cost for two: **Rs. {kpis["median_cost_for_two"]}**
- Restaurants without online ordering: **{kpis["restaurants_without_online_order"]}**
- Restaurants without table booking: **{kpis["restaurants_without_table_booking"]}**
- Highest rated restaurant: **{kpis["highest_rated_restaurant"]}** ({kpis["highest_rating"]}/5)
- Lowest rated restaurant: **{kpis["lowest_rated_restaurant"]}** ({kpis["lowest_rating"]}/5)

## Insights

1. **Dining restaurants dominate the sample.** Dining accounts for the majority of restaurant listings.
2. **Online ordering is still a gap.** {kpis["restaurants_without_online_order"]} restaurants do not offer online ordering.
3. **Table booking is uncommon.** {kpis["restaurants_without_table_booking"]} restaurants do not provide table booking.
4. **Most prices are customer-friendly.** The strongest cost band is {kpis["most_common_cost_band"]}, supporting affordable dining behavior.
5. **Votes add context to ratings.** Restaurants with strong ratings and higher vote counts are more reliable recommendations.

## Recommendations

1. Restaurants should enable online ordering to improve visibility and customer access.
2. Restaurants with dine-in positioning should test table booking to reduce friction for customers.
3. Customers should use votes along with ratings instead of relying only on rating score.
4. Zomato can promote mid-range restaurants because they match the dominant customer spending range.
5. High-performing categories such as Dining and Cafes can be used for targeted offers.

## Restaurant Type Summary

{markdown_table(tables["restaurant_type_summary"], ["restaurant_type", "restaurants", "average_rating", "average_cost_for_two", "total_votes", "online_order_yes"])}

## Top Rated Restaurants

{markdown_table(tables["top_rated_restaurants"][:10], ["name", "rate", "votes", "approx_cost_for_two", "listed_in_type", "online_order"])}
"""
    SUMMARY_PATH.write_text(summary, encoding="utf-8")


def build_dashboard(kpis: dict[str, object]) -> None:
    DASHBOARD_PATH.parent.mkdir(parents=True, exist_ok=True)
    dashboard = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Zomato Restaurant EDA Dashboard</title>
  <style>
    :root {{
      --red: #e23744;
      --red-dark: #ba1f2b;
      --ink: #202124;
      --muted: #6b7280;
      --line: #eaded8;
      --paper: #fffaf7;
      --cream: #fff3ec;
      --mint: #e9f7f3;
      --gold: #fff4d6;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Inter, Segoe UI, Arial, sans-serif;
      color: var(--ink);
      background: var(--paper);
    }}
    .topbar {{
      background: #ffffff;
      border-bottom: 1px solid var(--line);
      position: sticky;
      top: 0;
      z-index: 5;
    }}
    .topbar-inner {{
      width: min(1200px, calc(100% - 32px));
      min-height: 62px;
      margin: 0 auto;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-weight: 850;
      color: var(--red);
      font-size: 20px;
    }}
    .brand-mark {{
      width: 34px;
      height: 34px;
      border-radius: 50%;
      background: var(--red);
      color: #ffffff;
      display: grid;
      place-items: center;
      font-weight: 900;
    }}
    .nav-note {{
      color: var(--muted);
      font-size: 13px;
    }}
    .wrap {{
      width: min(1200px, calc(100% - 32px));
      margin: 0 auto;
    }}
    .hero {{
      padding: 30px 0 22px;
      background:
        linear-gradient(135deg, #fff7f2 0%, #ffffff 52%, #fff0f1 100%);
      border-bottom: 1px solid var(--line);
    }}
    .hero-layout {{
      display: grid;
      grid-template-columns: minmax(0, 0.92fr) minmax(360px, 1.08fr);
      gap: 28px;
      align-items: center;
    }}
    h1 {{
      margin: 0 0 14px;
      font-size: clamp(34px, 5vw, 58px);
      line-height: 1.05;
      letter-spacing: 0;
    }}
    .eyebrow {{
      margin: 0 0 12px;
      color: var(--red);
      font-size: 13px;
      font-weight: 850;
      text-transform: uppercase;
    }}
    .subhead {{
      margin: 0;
      color: #4b5563;
      line-height: 1.55;
      font-size: 16px;
    }}
    .hero-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 22px;
    }}
    .pill {{
      display: inline-flex;
      align-items: center;
      min-height: 34px;
      border-radius: 999px;
      padding: 0 14px;
      background: #ffffff;
      border: 1px solid var(--line);
      color: #4b5563;
      font-size: 13px;
      font-weight: 700;
    }}
    .hero-image {{
      width: 100%;
      display: block;
      border-radius: 8px;
      border: 1px solid var(--line);
      box-shadow: 0 18px 46px rgba(226, 55, 68, 0.12);
      background: #ffffff;
    }}
    main {{ padding: 26px 0 46px; }}
    .dashboard-shell {{
      display: grid;
      grid-template-columns: 280px minmax(0, 1fr);
      gap: 20px;
      align-items: start;
    }}
    .insight-rail {{
      display: grid;
      gap: 12px;
      position: sticky;
      top: 82px;
    }}
    .metric {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 15px;
      background: #ffffff;
    }}
    .metric.red {{ background: #fff0f1; }}
    .metric.mint {{ background: var(--mint); }}
    .metric.gold {{ background: var(--gold); }}
    .metric .value {{
      display: block;
      font-size: 30px;
      font-weight: 850;
      color: var(--ink);
      margin-bottom: 6px;
    }}
    .metric .label {{
      color: var(--muted);
      font-size: 13px;
      line-height: 1.35;
    }}
    .section-title {{
      margin: 4px 0 14px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }}
    .section-title h2 {{
      margin: 0;
      font-size: 22px;
      letter-spacing: 0;
    }}
    .section-title span {{
      color: var(--muted);
      font-size: 13px;
    }}
    .service-strip {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
      margin-bottom: 18px;
    }}
    .service-card {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 18px;
      background: #ffffff;
      min-height: 128px;
    }}
    .service-card strong {{
      display: block;
      font-size: 24px;
      margin-bottom: 8px;
    }}
    .service-card p {{
      margin: 0;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.45;
    }}
    .chart-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 18px;
    }}
    figure {{
      margin: 0;
      border: 1px solid var(--line);
      border-radius: 8px;
      overflow: hidden;
      background: white;
    }}
    figure.wide {{ grid-column: 1 / -1; }}
    figure img {{
      border-top: 4px solid #fff3ec;
    }}
    img {{
      width: 100%;
      display: block;
      height: auto;
    }}
    .note {{
      margin-top: 22px;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.45;
    }}
    @media (max-width: 820px) {{
      .topbar-inner {{ align-items: flex-start; flex-direction: column; padding: 14px 0; }}
      .hero-layout, .dashboard-shell, .service-strip, .chart-grid {{ grid-template-columns: 1fr; }}
      .insight-rail {{ position: static; }}
      figure.wide {{ grid-column: auto; }}
    }}
  </style>
</head>
<body>
  <div class="topbar">
    <div class="topbar-inner">
      <div class="brand"><span class="brand-mark">Z</span><span>Restaurant Insights</span></div>
      <div class="nav-note">Ratings | Cost | Service Availability | Restaurant Type</div>
    </div>
  </div>
  <header class="hero">
    <div class="wrap hero-layout">
      <div>
        <p class="eyebrow">Food-tech EDA dashboard</p>
        <h1>Zomato Restaurant EDA</h1>
        <p class="subhead">A portfolio-ready analysis of a public Zomato restaurant sample, focused on customer ratings, votes, price positioning, online order gaps, and table booking opportunities.</p>
        <div class="hero-actions">
          <span class="pill">148 restaurants</span>
          <span class="pill">Rs. {kpis["median_cost_for_two"]} median cost</span>
          <span class="pill">{kpis["restaurants_without_online_order"]} offline-only listings</span>
        </div>
      </div>
      <img class="hero-image" src="../assets/images/zomato_eda_banner.png" alt="Zomato Restaurant EDA themed banner">
    </div>
  </header>
  <main class="wrap">
    <div class="dashboard-shell">
      <aside class="insight-rail" aria-label="Key metrics">
        <div class="metric red"><span class="value">{kpis["total_restaurants"]}</span><span class="label">restaurants analyzed</span></div>
        <div class="metric"><span class="value">{kpis["average_rating"]}</span><span class="label">average rating out of 5</span></div>
        <div class="metric gold"><span class="value">Rs. {kpis["median_cost_for_two"]}</span><span class="label">median cost for two</span></div>
        <div class="metric mint"><span class="value">{kpis["restaurants_without_table_booking"]}</span><span class="label">without table booking</span></div>
        <div class="metric"><span class="value">{kpis["highest_rated_restaurant"]}</span><span class="label">highest rated restaurant</span></div>
      </aside>
      <section aria-label="Zomato EDA dashboard charts">
        <div class="section-title">
          <h2>Service Gaps</h2>
          <span>Operational opportunities for restaurants</span>
        </div>
        <div class="service-strip">
          <div class="service-card">
            <strong>{kpis["restaurants_without_online_order"]} restaurants</strong>
            <p>do not offer online ordering, creating a visibility and convenience gap for customers.</p>
          </div>
          <div class="service-card">
            <strong>{kpis["restaurants_without_table_booking"]} restaurants</strong>
            <p>do not provide table booking, leaving room for dine-in differentiation.</p>
          </div>
        </div>
        <div class="section-title">
          <h2>Restaurant Analytics</h2>
          <span>Category, price, rating, and vote behavior</span>
        </div>
        <div class="chart-grid">
          <figure><img src="../outputs/figures/service_availability.svg" alt="Service availability chart"></figure>
          <figure><img src="../outputs/figures/restaurant_type_distribution.svg" alt="Restaurant type distribution"></figure>
          <figure><img src="../outputs/figures/rating_band_distribution.svg" alt="Rating band distribution"></figure>
          <figure><img src="../outputs/figures/price_distribution.svg" alt="Price distribution"></figure>
          <figure class="wide"><img src="../outputs/figures/rating_vs_cost.svg" alt="Rating versus cost for two scatter plot"></figure>
          <figure class="wide"><img src="../outputs/figures/top_rated_restaurants.svg" alt="Top rated restaurants by vote support"></figure>
        </div>
      </section>
    </div>
    <p class="note">Dataset source: public Zomato restaurant sample used for educational EDA practice. This project is educational and is not affiliated with Zomato.</p>
  </main>
</body>
</html>
"""
    DASHBOARD_PATH.write_text(dashboard, encoding="utf-8")


def main() -> None:
    rows = read_rows()
    cleaned = clean_rows(rows)
    write_csv(PROCESSED_PATH, cleaned)
    kpis, tables = build_tables(cleaned)
    build_charts(cleaned, tables)
    build_summary(kpis, tables)
    build_dashboard(kpis)
    print(f"Rows loaded: {len(rows)}")
    print(f"Rows cleaned: {len(cleaned)}")
    print(f"Processed data: {PROCESSED_PATH.relative_to(PROJECT_ROOT)}")
    print(f"Tables: {TABLES_DIR.relative_to(PROJECT_ROOT)}")
    print(f"Figures: {FIGURES_DIR.relative_to(PROJECT_ROOT)}")
    print(f"Dashboard: {DASHBOARD_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
