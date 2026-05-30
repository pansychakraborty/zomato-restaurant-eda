# Zomato Restaurant EDA

![Zomato Restaurant EDA banner](assets/images/zomato_eda_banner.png)

An end-to-end Exploratory Data Analysis project on a public Zomato restaurant sample. The project analyzes restaurant ratings, votes, cost for two people, online ordering, table booking, and restaurant type trends to create practical recommendations for customers, restaurants, and food-tech platforms.

> This is an educational portfolio project and is not affiliated with Zomato.

## Project Overview

This project performs EDA on Zomato restaurant data to uncover patterns in restaurant discovery and customer engagement. The original notebook-style analysis has been expanded into a cleaner portfolio project with a reproducible Python pipeline, cleaned dataset, chart outputs, dashboard, and executive summary.

## Objective

The goal of this project is to:

- Analyze cost for two, online ordering, and table booking options across restaurants.
- Understand customer vote and rating patterns.
- Compare restaurant types such as Dining, Cafes, Buffet, and Other.
- Provide recommendations for restaurants and customers based on insights.

## Dataset

The dataset contains **148 entries** and **7 raw features**:

| Column | Description |
| --- | --- |
| `name` | Restaurant name |
| `online_order` | Whether online ordering is available |
| `book_table` | Whether table booking is available |
| `rate` | Restaurant rating out of 5 |
| `votes` | Number of customer votes |
| `approx_cost(for two people)` | Approximate cost for two people |
| `listed_in(type)` | Restaurant type/category |

Source: public Zomato restaurant sample from GitHub.

## Steps and Workflow

### 1. Data Cleaning

- Converted `rate` from values such as `4.1/5` into numeric ratings.
- Converted votes and approximate cost into numeric fields.
- Standardized Yes/No service fields.
- Renamed columns into analysis-friendly names.
- Created engineered columns such as rating band, cost band, and engagement score.

### 2. Exploratory Data Analysis

- Identified highest and lowest rated restaurants.
- Analyzed price distribution for two people.
- Compared online ordering and table booking availability.
- Counted restaurant types.
- Compared rating, votes, and cost behavior across restaurant categories.

### 3. Data Visualization

The project generates:

- Service availability chart
- Restaurant type distribution chart
- Rating band distribution chart
- Price distribution histogram
- Rating vs cost scatter plot
- Top rated restaurants chart

## Key Findings

- Highest rated restaurant: **Onesta** with a rating of **4.6/5**.
- Lowest rated restaurant: **Nandhini Deluxe** with a rating of **2.6/5**.
- **90 restaurants** do not have online ordering available.
- **140 restaurants** do not have table booking available.
- **Dining** is the most common restaurant type.
- The median cost for two people is **Rs. 400**.
- Most restaurants fall in the mid-range price segment.

## How to Run

This pipeline runs with standard Python only.

```bash
cd "Zomato Restaurant EDA"
python3 src/run_eda.py
```

The command regenerates:

- `data/processed/zomato_restaurants_cleaned.csv`
- `outputs/tables/*.csv`
- `outputs/figures/*.svg`
- `dashboard/index.html`
- `docs/executive_summary.md`

## Optional Notebook Workflow

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
jupyter lab
```

Open `notebooks/Zomato_EDA.ipynb`.

## Dashboard

Open `dashboard/index.html` in a browser to view the static dashboard.

