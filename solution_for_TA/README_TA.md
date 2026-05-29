# TA Notes and Reference Solution

This folder contains a complete reference implementation for the Spatial (Geo) Data Visualization lab.

## How to run

From the root folder:

```bash
shiny run --reload solution_for_TA/example_app_solution/app.py
```

## What the solution demonstrates

The solution contains seven visualization components:

1. **Interactive Vietnam coordinate map**
   - Folium basemap centered on Vietnam.
   - Province choropleth layer.
   - Sensor coordinates from `sensor_locations.csv`.
   - PM2.5 weighted heatmap.
   - Optional origin-destination flow layer.

2. **Static choropleth + sensor overlay**
   - Simplified province polygons are colored by the selected metric.
   - Sensor points are overlaid using longitude/latitude.
   - Point size represents PM2.5 reading.
   - Point color represents traffic index.

3. **Province ranking chart**
   - Horizontal bar chart sorted by selected metric.
   - Useful for checking whether the map pattern matches a non-map ranking.

4. **Sensor distribution chart**
   - Boxplot and jittered points by sensor type.
   - Shows that sensor-level variation can be hidden by province averages.

5. **Bubble scatter relationship chart**
   - X-axis is selected metric.
   - Y-axis is average PM2.5.
   - Bubble size represents population density.
   - A fitted line is added when enough data points exist.

6. **Daily PM2.5 trend chart**
   - Aggregates `sensor_readings_daily.csv` by date and sensor type.
   - Shows temporal change instead of a one-time spatial snapshot.

7. **Province flow map**
   - Draws origin-destination lines from `province_flows.csv`.
   - Line width represents daily trips.


## Debug fixes in this version

This version fixes three common TA-solution issues:

1. `colormap` is now created before sensor markers are drawn, so Folium marker colors work correctly.
2. The preview table removes duplicate columns when the selected metric is `pm25`, avoiding the pandas error about non-unique column labels.
3. The TA solution data loader now points back to the root-level `data/` folder.

## Suggested grading rubric

| Criterion | Points |
|---|---:|
| Correctly loads and filters spatial data | 15 |
| Interactive Vietnam map shows sensor coordinates accurately | 20 |
| Choropleth + sensor overlay is readable and correctly encoded | 20 |
| Non-map charts add meaningful comparison rather than decoration | 15 |
| Time-series or flow visualization is completed | 10 |
| Written interpretation identifies patterns and limitations | 15 |
| Code clarity and app usability | 5 |

## Expected interpretation notes

Students do not need to match the wording below exactly, but strong answers should mention similar ideas:

- Ha Noi and Ho Chi Minh City tend to show higher PM2.5 and higher density/traffic readings.
- Coastal/tourism/rural sensors tend to be lower than roadside or industrial sensors in this teaching dataset.
- Choropleths are useful for regional patterns, but they can hide within-province sensor variation.
- Point maps show exact monitoring locations, but points alone do not summarize regional context.
- Flow maps are useful for movement intensity, but they can become cluttered when there are many routes.
- The simplified polygons and synthetic data should not be treated as official evidence.

## Distribution suggestion

For students, distribute only:

```text
README.md
data/
example_app/
requirements.txt
```

Keep `solution_for_TA/` for instructors unless you intentionally want students to compare against the reference solution after submission.
