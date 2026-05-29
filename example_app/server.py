import matplotlib.pyplot as plt
import pandas as pd
from shiny import Inputs, Outputs, Session, reactive, render, ui

try:
    from .config import METRIC_LABELS, VIETNAM_CENTER, DEFAULT_ZOOM
    from .data import load_geojson, load_province_metrics, load_sensors, load_sensor_daily, load_flows
except ImportError:
    from config import METRIC_LABELS, VIETNAM_CENTER, DEFAULT_ZOOM
    from data import load_geojson, load_province_metrics, load_sensors, load_sensor_daily, load_flows


def filter_by_region(df: pd.DataFrame, region: str) -> pd.DataFrame:
    if region == "All" or "region" not in df.columns:
        return df.copy()
    return df[df["region"] == region].copy()


def selected_sensor_types(input) -> list[str]:
    chosen = list(input.sensor_types() or [])
    return chosen


def make_basic_folium_map(province_df: pd.DataFrame, sensor_df: pd.DataFrame, metric: str, layers: list[str]):
    # TODO Task 2 extension:
    # Add at least three layers: choropleth polygons, sensor coordinates, and a heatmap.
    # Hint: folium.Map, folium.Choropleth, folium.CircleMarker, plugins.HeatMap.
    import folium
    from folium import plugins

    geojson = load_geojson()
    m = folium.Map(location=VIETNAM_CENTER, zoom_start=DEFAULT_ZOOM, tiles="CartoDB positron")

    if "choropleth" in layers:
        folium.Choropleth(
            geo_data=geojson,
            data=province_df,
            columns=["province_id", metric],
            key_on="feature.properties.province_id",
            fill_color="YlOrRd",
            fill_opacity=0.70,
            line_opacity=0.30,
            legend_name=METRIC_LABELS[metric],
            name=f"Choropleth: {METRIC_LABELS[metric]}",
        ).add_to(m)

    if "sensors" in layers:
        marker_layer = plugins.MarkerCluster(name="Sensor coordinates")
        for _, row in sensor_df.iterrows():
            popup = (
                f"<b>{row['sensor_id']}</b><br>"
                f"{row['province']} - {row['sensor_type']}<br>"
                f"PM2.5: {row['pm25_reading']}<br>"
                f"Traffic index: {row['traffic_index']}"
            )
            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=max(3, row["pm25_reading"] / 5),
                popup=popup,
                tooltip=f"{row['sensor_id']} | {row['province']}",
                fill=True,
                fill_opacity=0.75,
                color="black",
                weight=1,
            ).add_to(marker_layer)
        marker_layer.add_to(m)

    if "heatmap" in layers and len(sensor_df) > 0:
        heat_data = sensor_df[["lat", "lon", "pm25_reading"]].values.tolist()
        plugins.HeatMap(heat_data, name="PM2.5 heatmap", radius=24, blur=16).add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)
    return m


def server(input: Inputs, output: Outputs, session: Session):
    @reactive.Calc
    def provinces_filtered() -> pd.DataFrame:
        return filter_by_region(load_province_metrics(), input.region())

    @reactive.Calc
    def sensors_filtered() -> pd.DataFrame:
        provinces = provinces_filtered()["province"].unique().tolist()
        chosen_types = selected_sensor_types(input)
        sensors = load_sensors()
        sensors = sensors[sensors["province"].isin(provinces)].copy()
        if chosen_types:
            sensors = sensors[sensors["sensor_type"].isin(chosen_types)].copy()
        return sensors

    @reactive.Calc
    def daily_filtered() -> pd.DataFrame:
        sensors = sensors_filtered()["sensor_id"].unique().tolist()
        return load_sensor_daily()[load_sensor_daily()["sensor_id"].isin(sensors)].copy()

    @output
    @render.table
    def summary_table():
        df = provinces_filtered()
        sensor_df = sensors_filtered()
        metric = input.metric()
        rows = [
            ("Selected region", input.region()),
            ("Number of provinces", len(df)),
            ("Number of visible sensors", len(sensor_df)),
            ("Selected metric", METRIC_LABELS[metric]),
            ("Metric minimum", round(float(df[metric].min()), 2)),
            ("Metric maximum", round(float(df[metric].max()), 2)),
            ("Metric mean", round(float(df[metric].mean()), 2)),
        ]
        return pd.DataFrame(rows, columns=["Metric", "Value"])

    @output
    @render.table
    def preview_table():
        cols = ["province", "region", "pm25", "green_space_m2_per_capita", "population_density", "tourism_index"]
        return provinces_filtered()[cols].head(12)

    @output
    @render.ui
    def vietnam_map():
        layers = list(input.map_layers() or [])
        m = make_basic_folium_map(provinces_filtered(), sensors_filtered(), input.metric(), layers)
        return ui.HTML(m._repr_html_())

    @output
    @render.text
    def map_commentary():
        return (
            "This map uses real longitude/latitude columns from sensor_locations.csv. "
            "Try turning layers on/off to compare province-level patterns against point-level readings."
        )

    @output
    @render.plot
    def choropleth_sensor_plot():
        # TODO Task 3:
        # Replace this starter plot with a proper polygon choropleth + sensor overlay.
        # Use load_geojson() and matplotlib Polygon/PatchCollection, then overlay sensor points.
        df = provinces_filtered()
        sensors = sensors_filtered()
        metric = input.metric()
        fig, ax = plt.subplots(figsize=(8, 6))
        ax.scatter(df["lon"], df["lat"], s=140, alpha=0.35, label="Province centroid")
        ax.scatter(sensors["lon"], sensors["lat"], s=sensors["pm25_reading"] * input.point_scale(), alpha=0.70, label="Sensor")
        for _, row in sensors.iterrows():
            ax.text(row["lon"], row["lat"] + 0.07, row["sensor_id"], fontsize=8, ha="center")
        ax.set_title(f"Starter overlay: {METRIC_LABELS[metric]} + sensor coordinates")
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        ax.legend()
        ax.grid(alpha=0.25)
        fig.tight_layout()
        return fig

    @output
    @render.text
    def choropleth_commentary():
        return "TODO: Explain one spatial cluster, one outlier, and one limitation of this map."

    @output
    @render.plot
    def ranking_plot():
        # TODO Task 4A: Improve color/labeling and show top/bottom provinces clearly.
        df = provinces_filtered().sort_values(input.metric(), ascending=True)
        metric = input.metric()
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.barh(df["province"], df[metric])
        ax.set_title(f"Province ranking by {METRIC_LABELS[metric]}")
        ax.set_xlabel(METRIC_LABELS[metric])
        fig.tight_layout()
        return fig

    @output
    @render.plot
    def sensor_distribution_plot():
        # TODO Task 4B: Compare PM2.5 distributions across sensor types.
        sensor_df = sensors_filtered()
        fig, ax = plt.subplots(figsize=(8, 5))
        if sensor_df.empty:
            ax.text(0.5, 0.5, "No sensors selected", ha="center", va="center")
        else:
            grouped = [g["pm25_reading"].values for _, g in sensor_df.groupby("sensor_type")]
            labels = [name for name, _ in sensor_df.groupby("sensor_type")]
            ax.boxplot(grouped, labels=labels, showmeans=True)
            ax.set_ylabel("PM2.5 reading")
            ax.set_title("Sensor PM2.5 distribution by type")
            ax.tick_params(axis="x", rotation=30)
        fig.tight_layout()
        return fig

    @output
    @render.table
    def sensor_table():
        return sensors_filtered().sort_values("pm25_reading", ascending=False).head(10)

    @output
    @render.plot
    def relationship_plot():
        # TODO Task 5: Add a trend line and use bubble size to encode population density.
        df = provinces_filtered().dropna(subset=[input.metric(), "pm25"])
        metric = input.metric()
        fig, ax = plt.subplots(figsize=(7.5, 5.5))
        ax.scatter(df[metric], df["pm25"], s=df["population_density"] / 10 + 30, alpha=0.7)
        for _, row in df.iterrows():
            ax.text(row[metric], row["pm25"], row["province"], fontsize=8)
        ax.set_title(f"Relationship: {METRIC_LABELS[metric]} vs PM2.5")
        ax.set_xlabel(METRIC_LABELS[metric])
        ax.set_ylabel("Average PM2.5")
        ax.grid(alpha=0.25)
        fig.tight_layout()
        return fig

    @output
    @render.text
    def relationship_commentary():
        return "TODO: Interpret direction, strength, outliers, and why this is not causal evidence."

    @output
    @render.plot
    def daily_pattern_plot():
        # TODO Task 6: Turn this into a clearer time-series story.
        daily = daily_filtered()
        fig, ax = plt.subplots(figsize=(9, 5))
        if daily.empty:
            ax.text(0.5, 0.5, "No daily readings selected", ha="center", va="center")
        else:
            trend = daily.groupby("date", as_index=False)["pm25_reading"].mean()
            ax.plot(trend["date"], trend["pm25_reading"], marker="o")
            ax.set_ylabel("Average PM2.5")
            ax.set_title("Daily PM2.5 trend across selected sensors")
            ax.tick_params(axis="x", rotation=30)
        fig.tight_layout()
        return fig

    @output
    @render.text
    def daily_commentary():
        return "TODO: Identify peak day, low day, and one possible explanation for the pattern."

    @output
    @render.plot
    def flow_plot():
        # TODO Task 7: Draw origin-destination flows on top of the Vietnam coordinate space.
        flows = load_flows()
        fig, ax = plt.subplots(figsize=(8, 7))
        province = provinces_filtered()
        ax.scatter(province["lon"], province["lat"], s=90)
        for _, row in province.iterrows():
            ax.text(row["lon"], row["lat"], row["province"], fontsize=8)
        for _, row in flows.iterrows():
            ax.plot([row["origin_lon"], row["dest_lon"]], [row["origin_lat"], row["dest_lat"]], alpha=0.25)
        ax.set_title("Starter flow map: province-to-province movement")
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        ax.grid(alpha=0.25)
        fig.tight_layout()
        return fig

    @output
    @render.text
    def flow_commentary():
        return "TODO: Which origin-destination link is strongest, and what story could explain it?"
