from abc import ABC
import os
from uuid import uuid4
from typing import Any, Literal
from datetime import datetime, timedelta, timezone

import seaborn as sns
import matplotlib
import matplotlib.pyplot as plt
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import SimpleDocTemplate, Table, Paragraph, Flowable
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import reportlab.rl_config

from perseus.datamanager import DatabaseManager, ReportingItem, Project

from .BaseService import BaseService

pdfmetrics.registerFont(TTFont("Vera", "Vera.ttf"))
pdfmetrics.registerFont(TTFont("VeraBd", "VeraBd.ttf"))
pdfmetrics.registerFont(TTFont("VeraIt", "VeraIt.ttf"))
pdfmetrics.registerFont(TTFont("VeraBI", "VeraBI.ttf"))
reportlab.rl_config.warnOnMissingFontGlyphs = 0

matplotlib.use("Agg")


class ReportingService(BaseService, ABC):
    @classmethod
    def initialize_reporting_item(
        cls,
        name: str,
        description: str | None = None,
        allow_single_project: bool = False,
        allow_time_frame: bool = True,
    ) -> bool:
        db_manager = DatabaseManager()
        return (
            db_manager.add_item(
                ReportingItem(
                    registered_service=cls.__name__,
                    name=name,
                    description=description,
                    allow_single_project=allow_single_project,
                    allow_time_frame=allow_time_frame,
                )
            )
            is not None
        )

    @classmethod
    def create_reporting_data(
        cls, start: str | None = None, end: str | None = None, **kwargs
    ) -> dict[str, Any]:
        return {}

    @classmethod
    def create_reporting_markdown(
        cls,
        data: dict[str, Any],
        start: str | None = None,
        end: str | None = None,
        **kwargs,
    ) -> list[str]:
        return []

    @classmethod
    def create_reporting_charts(
        cls,
        data: dict[str, Any],
        start: str | None = None,
        end: str | None = None,
        **kwargs,
    ) -> list[str]:
        return []

    @classmethod
    def create_reporting_documents(
        cls,
        data: dict[str, Any],
        start: str | None = None,
        end: str | None = None,
        **kwargs,
    ) -> list[str]:
        return []

    @classmethod
    def get_days(
        cls, start: str | None = None, end: str | None = None
    ) -> list[dict[str, Any]]:
        graph_start = datetime.fromisoformat(start) if start is not None else None
        if graph_start is not None:
            graph_start = graph_start.replace(hour=0, minute=0, second=0, microsecond=0)
        graph_end = datetime.fromisoformat(end) if end is not None else None
        if graph_end is not None:
            graph_end = graph_end.replace(
                hour=23, minute=59, second=59, microsecond=999999
            )

        if start is None or end is None:
            db_manager = DatabaseManager()
            all_projects = db_manager.get_items(Project)
            if all_projects is None:
                return []
            for project in all_projects:
                if start is None and (
                    graph_start is None or graph_start > project.start
                ):
                    graph_start = project.start
                if end is None and (graph_end is None or graph_end < project.end):
                    graph_end = project.end

        days = []

        moving_datetime = datetime.fromisoformat(graph_start.isoformat())
        while moving_datetime <= graph_end:
            days.append({"date": moving_datetime, "data": None})
            moving_datetime += timedelta(days=1)

        return days

    @classmethod
    def generate_similar_colors(cls, base_color: tuple[float, float, float], n: int):
        """
        Erzeugt n Farbvariationen rund um die base_color.
        """
        import colorsys

        r, g, b = base_color
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        variations = []
        for i in range(n):
            lightness = min(
                1.0, max(0.25, l + (i - n / 2) * 0.08)
            )  # variieren der Helligkeit
            r_new, g_new, b_new = colorsys.hls_to_rgb(h, lightness, s)
            variations.append((r_new, g_new, b_new))
        return variations

    FileFormat = Literal["svg", "png"]

    @classmethod
    def create_line_diagram(
        cls,
        labels: list[str],
        values: list[int | float],
        labels_axis_name: str,
        values_axis_name: str,
        file_format: FileFormat = "png",
        aspect_ratio: float = 2,
    ) -> str:
        file_name = f"{str(uuid4())}.{file_format}"
        sns.set_theme(style="whitegrid")
        plt.figure(figsize=(8, 5))
        sns.relplot(
            data={
                labels_axis_name: labels,
                values_axis_name: values,
            },
            x=labels_axis_name,
            y=values_axis_name,
            kind="line",
            aspect=aspect_ratio,
        )
        plt.savefig(
            f"{os.path.dirname(__file__)}/../temp/report-chart-{file_name}",
            format=file_format,
        )
        plt.close()
        return file_name

    @classmethod
    def create_multiple_line_diagram(
        cls,
        labels: list[str],
        values: dict[str, list[int | float]],
        labels_axis_name: str,
        values_axis_name: str,
        file_format: FileFormat = "png",
        aspect_ratio: float = 2,
    ) -> str:
        file_name = f"{str(uuid4())}.{file_format}"
        sns.set_theme(style="whitegrid")
        plt.figure(figsize=(8, 5))
        all_values = []
        hue = []
        for key, val in values.items():
            all_values.extend(val)
            hue.extend([key for i in range(len(val))])
        plot = sns.relplot(
            x=labels * len(values.keys()),
            y=all_values,
            kind="line",
            hue=hue,
            aspect=aspect_ratio,
            palette=sns.color_palette("rocket_r"),
        )
        plot.set_axis_labels(labels_axis_name, values_axis_name)
        plt.savefig(
            f"{os.path.dirname(__file__)}/../temp/report-chart-{file_name}",
            format=file_format,
        )
        plt.close()
        return file_name

    @classmethod
    def create_stacked_area_diagram(
        cls,
        labels: list[str],
        values: dict[str, list[int | float]],
        labels_axis_name: str,
        values_axis_name: str,
        extra_lines: dict[str, list[int | float]] | None = None,
        file_format: FileFormat = "png",
    ) -> str:
        file_name = f"{str(uuid4())}.{file_format}"
        sns.set_theme(style="whitegrid")
        colors = sns.color_palette("husl", len(values.keys()))
        fig, ax = plt.subplots(figsize=(8, 5))

        base = [0] * len(labels)
        for i, elem in enumerate(values.keys()):
            current_values = values[elem]
            ax.fill_between(
                labels,
                base,
                [base[j] + current_values[j] for j in range(len(labels))],
                label=elem,
                color=colors[i],
                alpha=0.6,
            )
            ax.plot(
                labels,
                [base[j] + current_values[j] for j in range(len(labels))],
                color=colors[i],
                linewidth=1,
            )
            base = [base[j] + current_values[j] for j in range(len(labels))]

        if extra_lines is not None:
            line_colors = sns.color_palette("rocket_r", len(extra_lines.keys()))
            for i, label in enumerate(extra_lines.keys()):
                ax.plot(
                    labels,
                    extra_lines[label],
                    label=label,
                    color=line_colors[i],
                    linestyle="dashed",
                    linewidth=1,
                )

        ax.set_xlabel(labels_axis_name, labelpad=10)
        ax.set_ylabel(values_axis_name)
        ax.legend()

        fig.subplots_adjust(bottom=0.18)

        fig.text(
            0.98,
            0.01,
            f"Created: {datetime.now(tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S %Z')}",
            ha="right",
            fontsize=10,
            color="gray",
        )

        plt.savefig(
            f"{os.path.dirname(__file__)}/../temp/report-chart-{file_name}",
            format=file_format,
        )
        plt.close()
        return file_name

    @classmethod
    def create_pie_chart(
        cls,
        labels: list[str],
        values: list[int | float],
        file_format: FileFormat = "png",
    ) -> str:
        file_name = f"{str(uuid4())}.{file_format}"
        plt.figure(figsize=(8, 5))
        plt.pie(values, labels=labels, autopct="%1.1f%%", startangle=140)
        plt.savefig(
            f"{os.path.dirname(__file__)}/../temp/report-chart-{file_name}",
            format=file_format,
        )
        plt.close()
        return file_name

    @classmethod
    def create_grouped_bar_chart(
        cls,
        labels: list[str],
        values: dict[str, list[int | float]],
        labels_axis_name: str,
        values_axis_name: str,
        extra_lines: dict[str, list[int | float]] | None = None,
        file_format: FileFormat = "png",
    ) -> str:
        file_name = f"{str(uuid4())}.{file_format}"
        sns.set_theme(style="whitegrid")

        num_groups = len(labels)
        num_bars = len(values)
        bar_width = 0.8 / num_bars
        bar_colors = sns.color_palette("husl", num_bars)

        fig, ax = plt.subplots(figsize=(8, 5))

        for i, (label, data) in enumerate(values.items()):
            positions = [x + i * bar_width for x in range(num_groups)]
            ax.bar(positions, data, width=bar_width, label=label, color=bar_colors[i])

        mid_positions = [x + bar_width * (num_bars - 1) / 2 for x in range(num_groups)]
        ax.set_xticks(mid_positions)
        ax.set_xticklabels(labels)

        if extra_lines:
            line_colors = sns.color_palette("rocket_r", len(extra_lines))
            for i, (line_label, line_values) in enumerate(extra_lines.items()):
                ax.plot(
                    mid_positions,
                    line_values,
                    label=line_label,
                    color=line_colors[i],
                    linestyle="dashed",
                    linewidth=1,
                )

        ax.set_xlabel(labels_axis_name, labelpad=10)
        ax.set_ylabel(values_axis_name)
        ax.legend()

        fig.autofmt_xdate(rotation=45)
        fig.subplots_adjust(bottom=0.18)
        fig.text(
            0.98,
            0.01,
            f"Created: {datetime.now(tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S %Z')}",
            ha="right",
            fontsize=10,
            color="gray",
        )

        save_path = f"{os.path.dirname(__file__)}/../temp/report-chart-{file_name}"
        plt.savefig(save_path, format=file_format)
        plt.close()
        return file_name

    @classmethod
    def create_grouped_stacked_bar_chart(
        cls,
        labels: list[str],
        values: dict[str, dict[str, list[int | float]]],
        labels_axis_name: str,
        values_axis_name: str,
        extra_lines: dict[str, list[int | float]] | None = None,
        file_format: FileFormat = "png",
    ) -> str:
        from datetime import datetime, timezone
        from uuid import uuid4
        import os
        import seaborn as sns
        import matplotlib.pyplot as plt

        file_name = f"{str(uuid4())}.{file_format}"
        sns.set_theme(style="whitegrid")

        num_groups = len(labels)
        num_grouped_bars = len(values)
        bar_width = 0.8 / num_grouped_bars
        fig, ax = plt.subplots(figsize=(10, 6))

        # Farben für gestapelte Segmente
        all_keys = []
        for group_name, stacks in values.items():
            for stack_name in stacks.keys():
                all_keys.append(f"{group_name} - {stack_name}")

        group_base_colors = sns.color_palette("Set2", len(values))
        color_map = {}

        for group_idx, (group_name, stack_data) in enumerate(values.items()):
            base_color = group_base_colors[group_idx]
            sub_colors = ReportingService.generate_similar_colors(
                base_color, len(stack_data)
            )
            for i, stack_name in enumerate(stack_data):
                key = f"{group_name} - {stack_name}"
                color_map[key] = sub_colors[i]

        for i, (group_name, stack_data) in enumerate(values.items()):
            group_position = [x + i * bar_width for x in range(num_groups)]
            base = [0] * num_groups
            for stack_name, stack_values in stack_data.items():
                key = f"{group_name} - {stack_name}"
                ax.bar(
                    group_position,
                    stack_values,
                    bottom=base,
                    width=bar_width,
                    label=key,
                    color=color_map[key],
                )
                base = [base[j] + stack_values[j] for j in range(num_groups)]

        # X-Ticks zentriert unter den Gruppen
        mid_positions = [
            x + bar_width * (num_grouped_bars - 1) / 2 for x in range(num_groups)
        ]
        ax.set_xticks(mid_positions)
        ax.set_xticklabels(labels)

        # Extra-Linien
        if extra_lines:
            line_colors = sns.color_palette("rocket_r", len(extra_lines))
            for i, (line_label, line_values) in enumerate(extra_lines.items()):
                if len(line_values) != num_groups:
                    raise ValueError(f"{line_label} hat falsche Länge.")
                ax.plot(
                    mid_positions,
                    line_values,
                    label=line_label,
                    color=line_colors[i],
                    linestyle="dashed",
                    linewidth=1,
                )

        ax.set_xlabel(labels_axis_name, labelpad=10)
        ax.set_ylabel(values_axis_name)
        ax.legend()
        fig.autofmt_xdate(rotation=45)
        fig.subplots_adjust(bottom=0.22)
        fig.text(
            0.98,
            0.01,
            f"Created: {datetime.now(tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S %Z')}",
            ha="right",
            fontsize=10,
            color="gray",
        )

        save_path = f"{os.path.dirname(__file__)}/../temp/report-chart-{file_name}"
        plt.savefig(save_path, format=file_format)
        plt.close()
        return file_name

    @classmethod
    def horizontal_bar_plot(
        cls,
        labels: list[str],
        values: list[int | float],
        labels_axis_name: str,
        values_axis_name: str,
        file_format: FileFormat = "png",
    ) -> str:
        file_name = f"{str(uuid4())}.{file_format}"
        sns.set_theme(style="whitegrid")
        fig, ax = plt.subplots(figsize=(8, 5))
        sns.set_color_codes("pastel")

        sns.barplot(
            data={
                labels_axis_name: labels,
                values_axis_name: values,
            },
            y=labels_axis_name,
            x=values_axis_name,
        )

        fig.tight_layout()

        plt.savefig(
            f"{os.path.dirname(__file__)}/../temp/report-chart-{file_name}",
            format=file_format,
        )
        plt.close()
        return file_name

    @classmethod
    def create_pdf(cls, title: str, *content: Flowable):
        filename = f"{str(uuid4())}.pdf"
        pdf_doc = SimpleDocTemplate(
            f"{os.path.dirname(__file__)}/../temp/{filename}",
            pagesize=A4,
            topMargin=72,
            bottomMargin=72,
            leftMargin=53,
            rightMargin=53,
        )

        def add_header(canvas: Canvas, doc: SimpleDocTemplate):
            page_width, page_height = A4
            logo = ImageReader(
                f"{os.path.dirname(__file__)}/../temp/favicon-pc2-512px.png"
            )
            logo_width, logo_height = logo.getSize()
            scaling_factor = 1
            if logo_height > 64:
                scaling_factor = 1 / (64 / logo_height)
            canvas.drawImage(
                f"{os.path.dirname(__file__)}/../temp/favicon-pc2-512px.png",
                page_width - (logo_width / scaling_factor) - 8,
                page_height - (logo_height / scaling_factor) - 8,
                width=logo_width / scaling_factor,
                height=logo_height / scaling_factor,
            )
            canvas.setFont("Vera", 20)
            canvas.drawString(53, page_height - 50, title)

            page_num = canvas.getPageNumber()
            canvas.setFont("Vera", 10)
            canvas.drawString(page_width / 2.0, 20, f"{page_num} / {doc.page}")

        pdf_doc.build(list(content), onFirstPage=add_header, onLaterPages=add_header)
