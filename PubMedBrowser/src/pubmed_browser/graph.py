import base64
from html import escape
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
    terms: list[str],
    cooccurrence_counts: dict[tuple[str, str], int],
    language: str = "en",
) -> str:
    if not terms:
        return '<svg viewBox="0 0 640 360" role="group"></svg>'

    radius = max(110, len(terms) * 30)
    width = max(640, radius * 2 + 160)
    height = radius * 2 + 120
    center = (width / 2, height / 2)
    node_radius = 32
    positions = [
        (
            center[0] + radius * cos(pi / 2 + 2 * pi * index / len(terms)),
            center[1] + radius * sin(pi / 2 + 2 * pi * index / len(terms)),
        )
        for index in range(len(terms))
    ]
    colors = _term_colors(len(terms))
    maximum_count = max(cooccurrence_counts.values(), default=0)
    graph_label = (
        "Grafiek met PubMed-zoektermen"
        if language == "nl"
        else "PubMed search term graph"
    )
    term_label = "Zoekterm" if language == "nl" else "Term"
    elements = [
        f'<svg class="term-graph-svg" viewBox="0 0 {width:g} {height:g}" '
        f'role="group" aria-label="{graph_label}">'
    ]
    for (first_term, second_term), count in cooccurrence_counts.items():
        if count <= 0 or first_term not in terms or second_term not in terms:
            continue
        first_position = positions[terms.index(first_term)]
        second_position = positions[terms.index(second_term)]
        delta_x = second_position[0] - first_position[0]
        delta_y = second_position[1] - first_position[1]
        distance = (delta_x**2 + delta_y**2) ** 0.5
        offset_x = node_radius * delta_x / distance
        offset_y = node_radius * delta_y / distance
        midpoint_x = (first_position[0] + second_position[0]) / 2
        midpoint_y = (first_position[1] + second_position[1]) / 2
        elements.append(
            f'<line x1="{first_position[0] + offset_x:g}" '
            f'y1="{first_position[1] + offset_y:g}" '
            f'x2="{second_position[0] - offset_x:g}" '
            f'y2="{second_position[1] - offset_y:g}" '
            f'stroke-width="{_edge_linewidth(count, maximum_count):g}" '
            'class="term-graph-edge"/>'
        )
        elements.append(
            f'<text x="{midpoint_x:g}" y="{midpoint_y:g}" '
            'class="term-graph-edge-label">'
            f"{count:,}</text>"
        )

    for index, (term, position, color) in enumerate(zip(terms, positions, colors)):
        safe_term = escape(term, quote=True)
        x, y = position
        elements.append(
            f'<g class="term-graph-node" role="button" tabindex="0" '
            f'aria-label="{term_label} {index + 1}: {safe_term}" '
            'aria-pressed="false" '
            f'data-term-index="{index}">'
            f'<title>{safe_term}</title>'
            f'<circle cx="{x:g}" cy="{y:g}" r="{node_radius}" fill="{color}"/>'
            f'<text x="{x:g}" y="{y + 5:g}" class="term-graph-index">'
            f"{index + 1}</text>"
            f'<text x="{x:g}" y="{y + node_radius + 20:g}" '
            'class="term-graph-label">'
            f"{safe_term}</text>"
            "</g>"
        )

    elements.append("</svg>")
    return "".join(elements)
