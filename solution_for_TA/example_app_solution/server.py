import numpy as np
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection, LineCollection
from matplotlib.patches import Polygon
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
    return list(input.sensor_types() or [])


def draw_choropleth(ax, geojson: dict, metrics_df: pd.DataFrame, metric: str, *, alpha=0.86):
    metric_lookup = metrics_df.set_index("province_id")[metric].to_dict()
    patches, values = [], []
    for feature in geojson["features"]:
        pid = feature["properties"]["province_id"]
        if pid not in metric_lookup:
            continue
        coords = feature["geometry"]["coordinates"][0]
        patches.append(Polygon(coords, closed=True))
        values.append(metric_lookup[pid])

    collection = PatchCollection(
        patches,
        cmap="viridis",
        edgecolor="black",
        linewidth=0.8,
        alpha=alpha,
    )
    collection.set_array(np.array(values, dtype=float))
    ax.add_collection(collection)

    for _, row in metrics_df.iterrows():
        ax.text(row["lon"], row["lat"], row["province"], fontsize=7, ha="center", va="center")

    ax.autoscale_view()
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(alpha=0.18)
    return collection


def make_solution_folium_map(province_df: pd.DataFrame, sensor_df: pd.DataFrame, metric: str, layers: list[str]):
    import folium
    from folium import plugins
    from branca.colormap import linear

    geojson = load_geojson()
    flows = load_flows()
    allowed_provinces = set(province_df["province"])
    flows = flows[
        flows["origin_province"].isin(allowed_provinces)
        | flows["destination_province"].isin(allowed_provinces)
    ].copy()

    m = folium.Map(location=VIETNAM_CENTER, zoom_start=DEFAULT_ZOOM, tiles="CartoDB positron", control_scale=True)

    # Create the sensor color scale before it is used by the CircleMarker layer.
    # The previous version created this after the marker loop, which caused:
    # UnboundLocalError: cannot access local variable 'colormap'.
    colormap = None
    if len(sensor_df) > 0:
        min_pm25 = float(sensor_df["pm25_reading"].min())
        max_pm25 = float(sensor_df["pm25_reading"].max())
        if min_pm25 == max_pm25:
            max_pm25 = min_pm25 + 1.0
        colormap = linear.YlOrRd_09.scale(min_pm25, max_pm25)
        colormap.caption = "Sensor PM2.5 reading"

    if "choropleth" in layers:
        folium.Choropleth(
            geo_data=geojson,
            data=province_df,
            columns=["province_id", metric],
            key_on="feature.properties.province_id",
            fill_color="YlOrRd",
            fill_opacity=0.72,
            line_opacity=0.35,
            legend_name=METRIC_LABELS[metric],
            name=f"Choropleth: {METRIC_LABELS[metric]}",
            highlight=True,
        ).add_to(m)

        tooltip = folium.GeoJsonTooltip(
            fields=["province", "region"],
            aliases=["Province", "Region"],
            localize=True,
        )
        folium.GeoJson(
            geojson,
            name="Province labels",
            style_function=lambda feature: {"fillOpacity": 0, "color": "#333", "weight": 0.6},
            tooltip=tooltip,
        ).add_to(m)

    if "sensors" in layers:
        sensor_layer = plugins.MarkerCluster(name="Sensor coordinates")
        for _, row in sensor_df.iterrows():
            popup = (
                f"<b>{row['sensor_id']}</b><br>"
                f"Province: {row['province']}<br>"
                f"Type: {row['sensor_type']}<br>"
                f"PM2.5 reading: {row['pm25_reading']}<br>"
                f"Traffic index: {row['traffic_index']}<br>"
                f"Temperature: {row['temperature_c']}°C"
            )
            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=max(4, row["pm25_reading"] / 4.6),
                popup=folium.Popup(popup, max_width=260),
                tooltip=f"{row['sensor_id']} | {row['province']} | PM2.5 {row['pm25_reading']}",
                color="black",
                weight=1,
                fill=True,
                fill_color=colormap(row["pm25_reading"]) if colormap is not None else "orange",
                fill_opacity=0.78,
            ).add_to(sensor_layer)
        sensor_layer.add_to(m)

    if "heatmap" in layers and len(sensor_df) > 0:
        heat_data = sensor_df[["lat", "lon", "pm25_reading"]].values.tolist()
        plugins.HeatMap(
            heat_data,
            name="PM2.5 weighted heatmap",
            radius=28,
            blur=18,
            min_opacity=0.35,
            max_zoom=8,
        ).add_to(m)

    if "flows" in layers and len(flows) > 0:
        max_trips = flows["daily_trips"].max()
        flow_group = folium.FeatureGroup(name="Province movement flows")
        for _, row in flows.iterrows():
            width = 1.2 + 6.0 * row["daily_trips"] / max_trips
            popup = (
                f"<b>{row['origin_province']} → {row['destination_province']}</b><br>"
                f"Type: {row['flow_type']}<br>Daily trips: {row['daily_trips']:,}"
            )
            folium.PolyLine(
                locations=[[row["origin_lat"], row["origin_lon"]], [row["dest_lat"], row["dest_lon"]]],
                weight=width,
                opacity=0.55,
                popup=popup,
                tooltip=f"{row['origin_province']} → {row['destination_province']}",
            ).add_to(flow_group)
        flow_group.add_to(m)

    if colormap is not None:
        colormap.add_to(m)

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
        ids = sensors_filtered()["sensor_id"].unique().tolist()
        return load_sensor_daily()[load_sensor_daily()["sensor_id"].isin(ids)].copy()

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
            ("Highest province", df.loc[df[metric].idxmax(), "province"]),
            ("Lowest province", df.loc[df[metric].idxmin(), "province"]),
        ]
        return pd.DataFrame(rows, columns=["Metric", "Value"])

    @output
    @render.table
    def preview_table():
        metric = input.metric()
        base_cols = [
            "province",
            "region",
            metric,
            "pm25",
            "green_space_m2_per_capita",
            "population_density",
            "tourism_index",
        ]
        # Keep the chosen metric near the front, but remove duplicates when metric == "pm25".
        # Pandas table rendering can fail when the same column label appears twice.
        cols = list(dict.fromkeys(base_cols))
        return provinces_filtered()[cols].sort_values(metric, ascending=False).head(12)

    @output
    @render.ui
    def vietnam_map():
        layers = list(input.map_layers() or [])
        m = make_solution_folium_map(provinces_filtered(), sensors_filtered(), input.metric(), layers)
        return ui.HTML(m._repr_html_())

    @output
    @render.text
    def map_commentary():
        sensor_df = sensors_filtered()
        if sensor_df.empty:
            return "No sensors are visible under the current filter."
        top = sensor_df.loc[sensor_df["pm25_reading"].idxmax()]
        return (
            f"The interactive map plots the lon/lat columns from sensor_locations.csv as real map markers on a Vietnam basemap. "
            f"The highest visible sensor is {top['sensor_id']} in {top['province']} "
            f"with PM2.5 = {top['pm25_reading']}. Toggle the heatmap to see concentration hotspots."
        )

    @output
    @render.plot
    def choropleth_sensor_plot():
        province_df = provinces_filtered()
        sensor_df = sensors_filtered()
        metric = input.metric()
        geojson = load_geojson()
        fig, ax = plt.subplots(figsize=(8.5, 7))
        collection = draw_choropleth(ax, geojson, province_df, metric)
        cbar = fig.colorbar(collection, ax=ax, fraction=0.046, pad=0.04)
        cbar.set_label(METRIC_LABELS[metric])
        if not sensor_df.empty:
            scatter = ax.scatter(
                sensor_df["lon"],
                sensor_df["lat"],
                s=sensor_df["pm25_reading"] * input.point_scale(),
                c=sensor_df["traffic_index"],
                cmap="plasma",
                edgecolor="black",
                linewidth=0.7,
                alpha=0.86,
            )
            cbar2 = fig.colorbar(scatter, ax=ax, fraction=0.046, pad=0.10)
            cbar2.set_label("Traffic index")
            for _, row in sensor_df.iterrows():
                ax.text(row["lon"], row["lat"] + 0.06, row["sensor_id"], fontsize=7, ha="center")
        ax.set_title("Static map: province choropleth + sensor overlay")
        fig.tight_layout()
        return fig

    @output
    @render.text
    def choropleth_commentary():
        df = provinces_filtered()
        metric = input.metric()
        high = df.loc[df[metric].idxmax(), "province"]
        low = df.loc[df[metric].idxmin(), "province"]
        return (
            f"For {METRIC_LABELS[metric]}, {high} is the highest and {low} is the lowest among visible provinces. "
            "The overlay helps compare province-level averages with local sensor readings."
        )

    @output
    @render.plot
    def ranking_plot():
        df = provinces_filtered().sort_values(input.metric(), ascending=True)
        metric = input.metric()
        fig, ax = plt.subplots(figsize=(8, 5.2))
        bars = ax.barh(df["province"], df[metric])
        ax.set_title(f"Province ranking by {METRIC_LABELS[metric]}")
        ax.set_xlabel(METRIC_LABELS[metric])
        ax.grid(axis="x", alpha=0.25)
        for bar in bars:
            width = bar.get_width()
            ax.text(width, bar.get_y() + bar.get_height()/2, f" {width:.1f}", va="center", fontsize=8)
        fig.tight_layout()
        return fig

    @output
    @render.plot
    def sensor_distribution_plot():
        sensor_df = sensors_filtered()
        fig, ax = plt.subplots(figsize=(8, 5.2))
        if sensor_df.empty:
            ax.text(0.5, 0.5, "No sensors selected", ha="center", va="center")
        else:
            groups = [(name, g["pm25_reading"].values) for name, g in sensor_df.groupby("sensor_type")]
            labels = [name.title() for name, _ in groups]
            values = [vals for _, vals in groups]
            ax.boxplot(values, labels=labels, showmeans=True)
            ax.scatter(
                np.repeat(np.arange(1, len(values)+1), [len(v) for v in values]),
                np.concatenate(values),
                alpha=0.65,
                s=42,
            )
            ax.set_ylabel("PM2.5 reading")
            ax.set_title("Sensor PM2.5 distribution by sensor type")
            ax.tick_params(axis="x", rotation=25)
            ax.grid(axis="y", alpha=0.22)
        fig.tight_layout()
        return fig

    @output
    @render.table
    def sensor_table():
        cols = ["sensor_id", "province", "sensor_type", "lon", "lat", "pm25_reading", "traffic_index", "temperature_c"]
        return sensors_filtered()[cols].sort_values("pm25_reading", ascending=False).head(10)

    @output
    @render.plot
    def relationship_plot():
        df = provinces_filtered().dropna(subset=[input.metric(), "pm25", "population_density"])
        metric = input.metric()
        fig, ax = plt.subplots(figsize=(8, 5.5))
        sizes = np.sqrt(df["population_density"]) * 16
        ax.scatter(df[metric], df["pm25"], s=sizes, alpha=0.70, edgecolor="black", linewidth=0.6)
        for _, row in df.iterrows():
            ax.text(row[metric], row["pm25"], row["province"], fontsize=7)
        if len(df) >= 3 and df[metric].nunique() > 1:
            slope, intercept = np.polyfit(df[metric], df["pm25"], 1)
            xs = np.linspace(df[metric].min(), df[metric].max(), 100)
            ax.plot(xs, intercept + slope * xs, linestyle="--", label="Linear fit")
            ax.legend()
        ax.set_title(f"Bubble scatter: {METRIC_LABELS[metric]} vs PM2.5")
        ax.set_xlabel(METRIC_LABELS[metric])
        ax.set_ylabel("Average PM2.5")
        ax.grid(alpha=0.25)
        fig.tight_layout()
        return fig

    @output
    @render.text
    def relationship_commentary():
        df = provinces_filtered().dropna(subset=[input.metric(), "pm25"])
        metric = input.metric()
        if len(df) < 3 or df[metric].nunique() <= 1:
            return "Not enough variation to interpret the relationship."
        corr = df[[metric, "pm25"]].corr().iloc[0, 1]
        direction = "positive" if corr > 0 else "negative"
        strength = "strong" if abs(corr) >= 0.7 else "moderate" if abs(corr) >= 0.4 else "weak"
        return (
            f"The correlation between {METRIC_LABELS[metric]} and PM2.5 is {corr:.2f}, "
            f"suggesting a {strength} {direction} association in this teaching dataset. "
            "This is exploratory and should not be interpreted as causal evidence."
        )

    @output
    @render.plot
    def daily_pattern_plot():
        daily = daily_filtered()
        fig, ax = plt.subplots(figsize=(9, 5.2))
        if daily.empty:
            ax.text(0.5, 0.5, "No daily readings selected", ha="center", va="center")
        else:
            trend = daily.groupby(["date", "sensor_type"], as_index=False)["pm25_reading"].mean()
            for sensor_type, g in trend.groupby("sensor_type"):
                ax.plot(g["date"], g["pm25_reading"], marker="o", linewidth=1.8, label=sensor_type.title())
            ax.set_ylabel("Average PM2.5")
            ax.set_title("Daily PM2.5 trend by selected sensor type")
            ax.tick_params(axis="x", rotation=30)
            ax.grid(alpha=0.24)
            ax.legend(ncols=2, fontsize=8)
        fig.tight_layout()
        return fig

    @output
    @render.text
    def daily_commentary():
        daily = daily_filtered()
        if daily.empty:
            return "No daily records are available after filtering."
        trend = daily.groupby("date")["pm25_reading"].mean()
        peak = trend.idxmax().date().isoformat()
        low = trend.idxmin().date().isoformat()
        return (
            f"Average PM2.5 peaks on {peak} and reaches its lowest level on {low}. "
            "The line chart turns the static sensor layer into a temporal pollution story."
        )

    @output
    @render.plot
    def flow_plot():
        province = provinces_filtered()
        visible = set(province["province"])
        flows = load_flows()
        flows = flows[flows["origin_province"].isin(visible) | flows["destination_province"].isin(visible)].copy()
        fig, ax = plt.subplots(figsize=(8.5, 7))
        draw_choropleth(ax, load_geojson(), province, "transport_access_score", alpha=0.28)
        if not flows.empty:
            segments = [
                [(row["origin_lon"], row["origin_lat"]), (row["dest_lon"], row["dest_lat"])]
                for _, row in flows.iterrows()
            ]
            widths = 0.7 + 5.0 * flows["daily_trips"] / flows["daily_trips"].max()
            lc = LineCollection(segments, linewidths=widths, alpha=0.55)
            ax.add_collection(lc)
            for _, row in flows.iterrows():
                mid_lon = (row["origin_lon"] + row["dest_lon"]) / 2
                mid_lat = (row["origin_lat"] + row["dest_lat"]) / 2
                ax.text(mid_lon, mid_lat, f"{row['daily_trips']/1000:.1f}k", fontsize=7, ha="center")
        ax.set_title("Origin-destination flow map: line width = daily trips")
        fig.tight_layout()
        return fig

    @output
    @render.text
    def flow_commentary():
        province = provinces_filtered()
        visible = set(province["province"])
        flows = load_flows()
        flows = flows[flows["origin_province"].isin(visible) | flows["destination_province"].isin(visible)].copy()
        if flows.empty:
            return "No flows are visible under the selected filter."
        top = flows.loc[flows["daily_trips"].idxmax()]
        return (
            f"The strongest visible link is {top['origin_province']} → {top['destination_province']} "
            f"with {top['daily_trips']:,} daily trips. The line-width encoding makes movement intensity visible."
        )
