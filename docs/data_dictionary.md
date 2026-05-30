# Data Dictionary

## Raw Columns

| Column | Description |
| --- | --- |
| `name` | Restaurant name. |
| `online_order` | Whether the restaurant supports online ordering. |
| `book_table` | Whether the restaurant supports table booking. |
| `rate` | Restaurant rating out of 5, originally stored as text such as `4.1/5`. |
| `votes` | Number of customer votes. |
| `approx_cost(for two people)` | Approximate cost for two people. |
| `listed_in(type)` | Restaurant type/category. |

## Engineered Columns

| Column | Description |
| --- | --- |
| `approx_cost_for_two` | Cleaned numeric version of approximate cost. |
| `listed_in_type` | Cleaned restaurant type. |
| `rating_band` | Rating grouped as Excellent, Good, Average, or Needs Improvement. |
| `cost_band` | Cost grouped as Budget, Mid Range, or Premium. |
| `highly_voted` | Yes when votes are at least 300. |
| `engagement_score` | Rating weighted by log-transformed vote count. |
