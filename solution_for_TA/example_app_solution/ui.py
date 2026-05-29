from shiny import ui

try:
    from .config import METRIC_LABELS
    from .data import get_regions, get_sensor_types
except ImportError:
    from config import METRIC_LABELS
    from data import get_regions, get_sensor_types

app_ui = ui.page_sidebar(
    ui.sidebar(
        ui.h3("Spatial controls — TA solution"),
        ui.input_select(
            "metric",
            "Province metric",
            choices=METRIC_LABELS,
            selected="pm25",
        ),
        ui.input_select(
            "region",
            "Region filter",
            choices=get_regions(),
            selected="All",
        ),
        ui.input_selectize(
            "sensor_types",
            "Sensor types",
            choices=get_sensor_types(),
            selected=list(get_sensor_types().keys()),
            multiple=True,
        ),
        ui.input_checkbox_group(
            "map_layers",
            "Interactive map layers",
            choices={
                "choropleth": "Province choropleth",
                "sensors": "Sensor coordinates",
                "heatmap": "PM2.5 heatmap",
                "flows": "Province flows",
            },
            selected=["choropleth", "sensors"],
        ),
        ui.input_slider("point_scale", "Sensor point size", min=2, max=14, value=7),
        ui.hr(),
        ui.markdown(
            "This lab asks you to connect **where** things happen with **how much** they happen."
        ),
    ),
    ui.h1("TA Solution: Spatial Data Visualization Lab"),
    ui.markdown(
        """
        Build a richer geo-dashboard from province polygons, sensor coordinates, daily readings,
        and origin-destination flows. The data are simplified for teaching, but the workflow is
        close to a real spatial visualization project.
        """
    ),
    ui.navset_tab(
        ui.nav_panel(
            "1. Data story",
            ui.layout_columns(
                ui.card(ui.card_header("Summary"), ui.output_table("summary_table")),
                ui.card(ui.card_header("Top rows"), ui.output_table("preview_table")),
                col_widths=(4, 8),
            ),
        ),
        ui.nav_panel(
            "2. Vietnam coordinate map",
            ui.markdown("Sensor longitude/latitude points are rendered directly on a Vietnam basemap."),
            ui.output_ui("vietnam_map"),
            ui.output_text_verbatim("map_commentary"),
        ),
        ui.nav_panel(
            "3. Choropleth + sensor overlay",
            ui.output_plot("choropleth_sensor_plot"),
            ui.output_text_verbatim("choropleth_commentary"),
        ),
        ui.nav_panel(
            "4. Ranking & distribution",
            ui.layout_columns(
                ui.card(ui.card_header("Province ranking"), ui.output_plot("ranking_plot")),
                ui.card(ui.card_header("Sensor distribution"), ui.output_plot("sensor_distribution_plot")),
                col_widths=(6, 6),
            ),
            ui.output_table("sensor_table"),
        ),
        ui.nav_panel(
            "5. Spatial relationship",
            ui.output_plot("relationship_plot"),
            ui.output_text_verbatim("relationship_commentary"),
        ),
        ui.nav_panel(
            "6. Temporal pattern",
            ui.output_plot("daily_pattern_plot"),
            ui.output_text_verbatim("daily_commentary"),
        ),
        ui.nav_panel(
            "7. Flow map challenge",
            ui.output_plot("flow_plot"),
            ui.output_text_verbatim("flow_commentary"),
        ),
    ),
)
