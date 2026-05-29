# Python Shiny Lab: Spatial (Geo) Data Visualization

This lab builds a mini **Vietnam geo-dashboard** using a compact teaching dataset. Students will combine province-level indicators, sensor coordinates, daily sensor readings, simplified GeoJSON polygons, and origin-destination flows.

The dataset is intentionally simplified and partly synthetic. The province polygons are **not official administrative boundaries**. The goal is to practice spatial visualization thinking: how to map geographic units, point coordinates, time-series readings, and movement flows in one interactive dashboard.

## What makes this lab more interesting?

Compared with a basic choropleth-only exercise, this lab asks students to create several visual stories from the same dataset:

1. **Vietnam coordinate map**: plot sensor longitude/latitude directly on a Vietnam basemap.
2. **Interactive layer map**: toggle choropleth, sensor markers, PM2.5 heatmap, and movement flows.
3. **Choropleth + point overlay**: compare province averages against local sensor readings.
4. **Ranking chart**: identify top/bottom provinces for a selected metric.
5. **Sensor distribution chart**: compare PM2.5 across sensor types.
6. **Bubble scatter**: explore associations between urban indicators and PM2.5.
7. **Daily trend chart**: turn static sensor points into a time-series story.
8. **Origin-destination flow map**: show movement intensity between provinces.

The app uses Shiny for Python for the dashboard structure. Shiny for Python supports standard input widgets such as select/selectize controls, which are useful for filtering map layers and metrics. Folium is used for the interactive basemap because it can create Leaflet maps, use built-in tile layers such as OpenStreetMap/CartoDB, and add GeoJSON/marker/heatmap layers. The lab structure follows the earlier week-style app folder pattern, with a student scaffold and a separate TA solution.

## Dataset overview

The folder `data/` contains five files:

| File | Meaning |
|---|---|
| `vn_province_metrics.csv` | Province-level indicators such as PM2.5, green space, density, transport access, tourism index, and urbanization rate |
| `sensor_locations.csv` | Point-level monitoring stations with longitude, latitude, PM2.5 reading, traffic index, temperature, and sensor type |
| `sensor_readings_daily.csv` | 21-day synthetic daily sensor readings for temporal visualization |
| `province_flows.csv` | Origin-destination movement flows between selected provinces/cities |
| `vn_provinces_simplified.geojson` | Simplified teaching polygons for selected Vietnamese provinces/cities |

Useful questions for this lab:

- Which provinces have higher PM2.5 or population density?
- Do high PM2.5 provinces also contain high PM2.5 local sensors?
- Are roadside/industrial sensors visibly different from park/coastal/tourism sensors?
- Do daily PM2.5 patterns differ by sensor type?
- Which movement links dominate the simplified flow network?
- What does a map reveal that a ranking chart or scatter plot cannot?

## Folder structure

```text
week13_spatial_geo_data_visualization/
├── README.md
├── requirements.txt
├── data/
│   ├── province_flows.csv
│   ├── sensor_locations.csv
│   ├── sensor_readings_daily.csv
│   ├── vn_province_metrics.csv
│   └── vn_provinces_simplified.geojson
├── example_app/
│   ├── __init__.py
│   ├── app.py
│   ├── config.py
│   ├── data.py
│   ├── server.py
│   └── ui.py
└── solution_for_TA/
    ├── README_TA.md
    └── example_app_solution/
        ├── __init__.py
        ├── app.py
        ├── config.py
        ├── data.py
        ├── server.py
        └── ui.py
```

## How to run the student lab app

Open a terminal inside this folder, then run:

```bash
python -m venv .venv
```

Activate the environment:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the student scaffold:

```bash
shiny run --reload example_app/app.py
```

Then open the local URL shown in the terminal.

## Lab tasks for students

### Task 1 — Read the spatial data model

Open all files in `data/` and identify:

- which columns represent longitude and latitude;
- which file contains polygon geometry;
- which file contains point geometry;
- which file contains time-series data;
- which file contains origin-destination flows;
- which key can connect sensors to provinces.

### Task 2 — Visualize coordinates on the Vietnam map

Open `example_app/server.py` and inspect `make_basic_folium_map()`.

Your first goal is to make the coordinate map meaningful:

- show sensor points on a Vietnam basemap;
- add useful popups/tooltips;
- size points by `pm25_reading`;
- allow filtering by region and sensor type;
- add at least one additional layer such as heatmap or flow lines.

### Task 3 — Build choropleth + sensor overlay

Complete `choropleth_sensor_plot()`.

Your static map should:

- draw simplified province polygons;
- color provinces by the selected metric;
- overlay sensor coordinates;
- size sensor points by `pm25_reading`;
- color sensor points by `traffic_index` or `sensor_type`;
- include a title, labels, and colorbar.

### Task 4 — Add non-map comparisons

Improve `ranking_plot()` and `sensor_distribution_plot()`.

Your charts should answer:

- Which provinces rank highest/lowest for the selected metric?
- Which sensor types tend to report higher PM2.5?
- Does the non-map view confirm or challenge what the map suggests?

### Task 5 — Explain spatial relationships

Improve `relationship_plot()`.

Your plot should:

- compare the selected metric with average PM2.5;
- use bubble size to represent `population_density`;
- add a trend line if possible;
- label important outliers.

### Task 6 — Create a temporal pollution story

Improve `daily_pattern_plot()` using `sensor_readings_daily.csv`.

Your chart should:

- aggregate PM2.5 by date and sensor type or province;
- show at least two lines when possible;
- identify peak and low days in the written commentary.

### Task 7 — Create a flow map challenge

Improve `flow_plot()` using `province_flows.csv`.

Your chart should:

- draw province-to-province lines;
- make line width proportional to `daily_trips`;
- label the strongest links;
- explain one plausible story from the flow pattern.

### Task 8 — Reflection

Write 6–8 sentences answering:

1. What did the interactive Vietnam map reveal that a table did not?
2. What did the choropleth reveal that a point map did not?
3. What did the sensor points reveal that province averages did not?
4. Which non-map visualization was most useful and why?
5. What are two limitations of this simplified spatial dataset?

## Expected student deliverables

Students should submit:

1. updated `server.py`;
2. one screenshot of the interactive Vietnam map;
3. one screenshot of the choropleth + sensor overlay;
4. one screenshot of a non-map chart;
5. a short written reflection for Task 8.

## Solution for TA

A complete reference solution is included in:

```text
solution_for_TA/example_app_solution/
```

To run the TA solution:

```bash
shiny run --reload solution_for_TA/example_app_solution/app.py
```

The TA solution includes:

- a complete interactive Folium map with Vietnam basemap, sensor coordinates, choropleth, heatmap, and movement flows;
- a static choropleth + sensor overlay;
- a province ranking chart;
- a sensor-type PM2.5 distribution chart;
- a bubble scatter with fitted trend line;
- a daily PM2.5 time-series chart;
- a province flow map;
- suggested grading notes in `solution_for_TA/README_TA.md`.

The solution is intentionally included in a separate folder so instructors can distribute either the whole package or only the student-facing scaffold.
