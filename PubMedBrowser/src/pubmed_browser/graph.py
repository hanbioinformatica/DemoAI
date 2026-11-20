import base64
from io import BytesIO
from math import cos, pi, sin

from matplotlib import colormaps
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import to_hex
from matplotlib.figure import Figure
from matplotlib.ticker import StrMethodFormatter


def _term_colors(term_count: int) -> list[str]:
    color_map = colormaps["turbo"]
    return [
        to_hex(color_map((index + 0.5) / term_count))
        for index in range(term_count)
    ]


def render_publication_chart(
    annual_counts: list[dict[str, int]], language: str = "en"
) -> str:
    years = [item["year"] for item in annual_counts]
    counts = [item["count"] for item in annual_counts]

    figure = Figure(figsize=(9.2, 4.4), constrained_layout=True)
    canvas = FigureCanvasAgg(figure)
    axes = figure.subplots()
    bars = axes.bar(years, counts, width=0.72, color="#237a68")

    axes.set_xlabel("Publicatiejaar" if language == "nl" else "Publication year")
    axes.set_ylabel("Artikelen" if language == "nl" else "Articles")
    axes.set_xticks(years)
    axes.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    axes.set_ylim(0, max(counts, default=0) * 1.15 or 1)
    axes.grid(axis="y", color="#dce5e1", linewidth=0.8)
    axes.set_axisbelow(True)
    axes.spines["top"].set_visible(False)
    axes.spines["right"].set_visible(False)
    axes.bar_label(bars, labels=[f"{count:,}" for count in counts], padding=3, fontsize=8)

    image = BytesIO()
    canvas.print_png(image)
    encoded_image = base64.b64encode(image.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded_image}"


def render_term_publication_chart(
    term_counts: dict[str, list[dict[str, int]]],
    language: str = "en",
) -> str:
    terms = list(term_counts)
    years = sorted(
        {item["year"] for counts in term_counts.values() for item in counts}
    )
    counts_by_year = {
        term: {item["year"]: item["count"] for item in counts}
        for term, counts in term_counts.items()
    }

    figure = Figure(figsize=(10.5, 4.8), constrained_layout=True)
    canvas = FigureCanvasAgg(figure)
    axes = figure.subplots()
    positions = list(range(len(years)))
    bar_width = 0.8 / len(terms)
    colors = _term_colors(len(terms))

    for index, term in enumerate(terms):
        offset = (index - (len(terms) - 1) / 2) * bar_width
        bars = axes.bar(
            [position + offset for position in positions],
            [counts_by_year[term].get(year, 0) for year in years],
            width=bar_width,
            color=colors[index],
            label=f"{index + 1}. {term}",
        )
        axes.bar_label(
            bars,
            labels=[
                f"{counts_by_year[term].get(year, 0):,}"
                if counts_by_year[term].get(year, 0)
                else ""
                for year in years
            ],
            padding=3,
            fontsize=7,
        )

    axes.set_xlabel("Publicatiejaar" if language == "nl" else "Publication year")
    axes.set_ylabel("Artikelen" if language == "nl" else "Articles")
    axes.set_xticks(positions, years)
    axes.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    maximum_count = max(
        (count for counts in counts_by_year.values() for count in counts.values()),
        default=0,
    )
    axes.set_ylim(0, maximum_count * 1.2 or 1)
    axes.grid(axis="y", color="#dce5e1", linewidth=0.8)
    axes.set_axisbelow(True)
    axes.spines["top"].set_visible(False)
    axes.spines["right"].set_visible(False)
    legend_title = "Termindex" if language == "nl" else "Term index"
    axes.legend(title=legend_title, loc="upper left", bbox_to_anchor=(1.01, 1))

    image = BytesIO()
    canvas.print_png(image)
    encoded_image = base64.b64encode(image.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded_image}"


def _edge_linewidth(count: int, maximum_count: int) -> float:
    return 1 + 5 * count / maximum_count


def render_term_graph(
    terms: list[str], cooccurrence_counts: dict[tuple[str, str], int]
) -> str:
    radius = max(1, len(terms) * 0.23)
    figure = Figure(
        figsize=(max(6, len(terms) * 1.7), max(2.7, radius * 2.2)),
        constrained_layout=True,
    )
    canvas = FigureCanvasAgg(figure)
    axes = figure.subplots()
    positions = {
        term: (
            radius * cos(pi / 2 + 2 * pi * index / len(terms)),
            radius * sin(pi / 2 + 2 * pi * index / len(terms)),
        )
        for index, term in enumerate(terms)
    }
    colors = _term_colors(len(terms))
    maximum_count = max(cooccurrence_counts.values(), default=0)

    for (first_term, second_term), count in cooccurrence_counts.items():
        if count <= 0:
            continue
        first_position = positions[first_term]
        second_position = positions[second_term]
        axes.plot(
            [first_position[0], second_position[0]],
            [first_position[1], second_position[1]],
            color="#899a97",
            linewidth=_edge_linewidth(count, maximum_count),
            alpha=0.7,
            zorder=1,
        )
        axes.text(
            (first_position[0] + second_position[0]) / 2,
            (first_position[1] + second_position[1]) / 2,
            f"{count:,}",
            ha="center",
            va="center",
            fontsize=8,
            color="#17272a",
            bbox={"boxstyle": "round,pad=0.15", "facecolor": "white", "alpha": 0.9},
            zorder=2,
        )

    ordered_positions = [positions[term] for term in terms]
    axes.scatter(
        [position[0] for position in ordered_positions],
        [position[1] for position in ordered_positions],
        s=900,
        c=colors,
        edgecolors="white",
        linewidths=2,
        zorder=3,
    )
    for index, (position, term) in enumerate(zip(ordered_positions, terms)):
        axes.text(
            position[0],
            position[1],
            str(index + 1),
            ha="center",
            va="center",
            color="white",
            fontsize=12,
            fontweight="bold",
            zorder=4,
        )
        axes.text(
            position[0] * 1.2,
            position[1] * 1.2,
            term,
            ha="center",
            va="center",
            color="#17272a",
            fontsize=10,
        )

    axes.set_xlim(-radius * 1.5, radius * 1.5)
    axes.set_ylim(-radius * 1.5, radius * 1.5)
    axes.axis("off")

    image = BytesIO()
    canvas.print_png(image)
    encoded_image = base64.b64encode(image.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded_image}"