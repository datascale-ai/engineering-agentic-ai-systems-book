"""Regression checks for the English diagrams redrawn for a 140 mm proof."""

import json
import math
from pathlib import Path
import re
from xml.etree import ElementTree as ET

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]


def chapter_path(chapter):
    return next((ROOT / "docs/en").glob(f"part*/ch{chapter:02d}_*.md"))


def figure(chapter, index, language="en"):
    # Manuscript order is authoritative. The two Ch39 source stems are reversed.
    page = ROOT / "docs" / language / chapter_path(chapter).relative_to(ROOT / "docs/en")
    refs = re.findall(r"!\[.*?\]\(([^)]+)\)", page.read_text(encoding="utf-8"))
    return ET.parse(page.parent / refs[index - 1]).getroot()


def test_book_map_matches_part_titles():
    labels = [node.text for node in figure(1, 3).findall(".//{*}text")]
    for number in range(1, 10):
        page = ROOT / f"docs/en/part{number}/index.md"
        title = page.read_text(encoding="utf-8").splitlines()[0]
        part, name = title.removeprefix("# ").split(": ", 1)
        assert part in labels and name in labels


@pytest.mark.parametrize("language", ["en", "zh"])
def test_routing_plot_matches_table_7_4(language):
    path = ROOT / "docs" / language / chapter_path(7).relative_to(ROOT / "docs/en")
    source = path.read_text(encoding="utf-8")
    table = source.split('id="tab-7-4"', 1)[1].split("\n\n", 3)[2]
    points = figure(7, 2, language)
    labels = [" ".join(node.text.split()) for node in points.findall(".//{*}text")]
    markers = {g.attrib["data-policy"]: g[0] for g in points.findall(".//{*}g[@data-policy]")}
    assert len(markers) == 3
    for row in table.splitlines()[2:]:
        policy, checks, eligible, _, total, displayed_cost, _ = map(str.strip, row.strip("|").split("|"))
        escalation = policy in ("Escalation after verification", "验证后升级")
        if language == "en":
            expected = "40 explicit checks" if escalation else "Endpoint verdict"
        else:
            expected = "显式验证 40 次" if escalation else "端点判定"
        assert checks == expected
        successes, tasks = map(int, eligible.split("/"))
        cost = int(total) / successes
        assert displayed_cost == f"{cost:.2f}"
        cost_label = "Cost " if language == "en" else "成本 "
        assert policy in labels and f"{eligible} · {cost_label}{displayed_cost}" in labels
        marker = markers.pop(policy)
        if marker.tag.endswith("circle"):
            x, y = float(marker.get("cx")), float(marker.get("cy"))
        elif marker.tag.endswith("rect"):
            x = float(marker.get("x")) + float(marker.get("width")) / 2
            y = float(marker.get("y")) + float(marker.get("height")) / 2
        else:
            vertices = [tuple(map(float, pair.split(","))) for pair in marker.get("points").split()]
            x, y = (sum(coords) / len(vertices) for coords in zip(*vertices))
        # Axes cover cost 4–6 and success 60–100%. Use unrounded cost for geometry.
        assert math.isclose(x, 98 + 300 * (cost - 4), abs_tol=0.001)
        assert math.isclose(y, 390 - 780 * (successes / tasks - 0.6), abs_tol=0.001)
    assert not markers


def test_context_budget_uses_the_same_totals_in_both_figures():
    for language in ("en", "zh"):
        svg = figure(6, 1, language)
        labels = " ".join(node.text for node in svg.findall(".//{*}text"))
        for evidence in (2500, 1800):
            total = 2900 + evidence + 600 + 180
            assert f"2,900 + {evidence:,} + 600 + 180 = {total:,}" in labels
        assert "520" in labels


def test_latency_points_match_simulation():
    log = ROOT / "examples/ch24/interrupt_timeline.jsonl"
    rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    expected = {(r["strategy"], r["case_id"]): r for r in rows}
    points = figure(24, 3).findall(".//{*}g[@data-case]")
    assert len(points) == len(expected) == len(rows)
    for point in points:
        key = point.attrib["data-policy"], point.attrib["data-case"]
        row = expected.pop(key)
        latency = row["visible_stop_latency_ms"]
        assert float(point.attrib["data-ms"]) == latency
        # The full policy has an explicitly expanded 0–70 ms axis.
        extent = 70 if key[0] == "cancel_plus_gen_and_flush" else 900
        symbol, = point
        if row["backpressure_active"]:
            center = float(symbol.attrib["x"]) + float(symbol.attrib["width"]) / 2
        else:
            center = float(symbol.attrib["cx"])
        assert abs(center - (40 + 672 * latency / extent)) < 0.001


def test_trace_fields_match_assertion_contract():
    config = ROOT / "examples/ch38/trace_assertions.yaml"
    contract = yaml.safe_load(config.read_text(encoding="utf-8"))
    labels = [node.text for node in figure(38, 3).findall(".//{*}text")]
    start = labels.index("Compare across versions") + 1
    split = labels.index("Exclude from exact comparison")
    assert labels[start:split] == contract["stable_fields"]
    assert labels[split + 1:] == contract["allowed_variable_fields"]


def test_localized_figures_use_the_same_geometry():
    for chapter, index in [(19, 1), (21, 2), (28, 2), (30, 2), (36, 1), (36, 2)]:
        en = figure(chapter, index)
        zh = figure(chapter, index, "zh")
        assert re.search(r"[一-鿿]", zh.findtext("{*}title"))
        assert not re.search(r"[一-鿿]", en.findtext("{*}title"))
        assert en.attrib["viewBox"] == zh.attrib["viewBox"]
        assert [(n.tag, n.attrib) for n in en] == [(n.tag, n.attrib) for n in zh]


def test_recovery_figures_match_chapter_results():
    def cells(chapter, prefix):
        lines = chapter_path(chapter).read_text(encoding="utf-8").splitlines()
        row, = [line for line in lines if line.startswith(f"| {prefix} |")]
        return [value.strip() for value in row.strip("|").split("|")]

    attempts = cells(28, "Downstream attempts for one timeout or slow tool")[1:]
    labels = [n.text for n in figure(28, 2).findall(".//{*}text")]
    assert f"Up to 3 × 3 × 3 = {attempts[0]} downstream attempts" in labels
    assert f"{attempts[1]} attempts" in labels
    assert f"{attempts[2]} attempt" in labels
    assert "One attempt with isolation" in labels
    assert "circuit breaker" not in figure(28, 2).findtext("{*}desc").lower()

    labels = [n.text for n in figure(30, 2).findall(".//{*}text")]
    for name, heading in [
        ("Full version rollback", "Versions alone"),
        ("Versions, caches, and in-flight tasks addressed", "Coordinated recovery"),
    ]:
        hits, total = cells(30, name)[3].split("/")
        start = labels.index(heading)
        assert f"{hits} of {total} queries recovered." in labels[start + 1:start + 4]


@pytest.mark.parametrize("language", ["en", "zh"])
def test_runtime_outcomes_and_peak_steps_match_archive(language):
    data = json.loads((ROOT / "examples/ch22/results/runtime_metrics.json").read_text())
    svg = figure(22, 3, language)
    # Use the plotted axes as the scales. The labels and segment boundaries
    # must agree with the archive even if the figure is resized.
    keys = ("completed", "cancelled", "rejected_overload")
    legend = {g.get("data-key"): g for g in svg.findall("{*}g[@data-key]")}
    assert set(legend) == set(keys)
    assert legend["completed"][0].get("fill") != legend["cancelled"][0].get("fill")
    assert len(legend["rejected_overload"].findall("{*}polyline")) >= 2
    labels = [t.text for t in svg.findall("{*}text")]
    names = ["Serial", "Unbounded", "Bounded"] if language == "en" else ["串行", "无界并发", "有界并发"]
    assert [name for name in labels if name in names] == names * 2
    legend_names = ["Completed", "Canceled", "Rejected"] if language == "en" else ["完成", "取消", "拒绝"]
    assert [name for name in labels if name in legend_names] == legend_names
    ticks = [t for t in svg.findall("{*}text") if t.text.isdigit()]
    assert [int(t.text) for t in ticks] == list(range(0, 51, 10)) + list(range(0, 31, 10))

    def axis(ticks):
        x0 = float(ticks[0].get("x"))
        unit = (float(ticks[-1].get("x")) - x0) / int(ticks[-1].text)
        assert unit > 0
        for tick in ticks:
            assert float(tick.get("x")) == pytest.approx(x0 + unit * int(tick.text), abs=0.001)
        return x0, unit

    start, task_width = axis(ticks[:6])
    baseline, step_width = axis(ticks[6:])
    groups = svg.findall("{*}g[@data-policy]")
    previous = {}
    expected = 0
    for policy in ("serial", "unbounded_concurrency", "bounded_concurrency"):
        row = data[policy]
        assert row["failed"] == 0
        assert sum(row[k] for k in keys) == row["total_tasks"] == 50
        x = start
        for metric in (*keys, "peak_in_flight"):
            value = row[metric]
            if not value:
                continue
            expected += 1
            group, = [
                g for g in groups
                if g.get("data-policy") == policy and g.get("data-metric") == metric
            ]
            bar = group.find("{*}rect")
            assert group.findtext("{*}text") == str(value)
            is_peak = metric == "peak_in_flight"
            assert float(bar.get("x")) == pytest.approx(baseline if is_peak else x)
            assert float(bar.get("width")) == pytest.approx(
                value * (step_width if is_peak else task_width), abs=0.001
            )
            if metric == "completed" or is_peak:
                y = float(bar.get("y"))
                assert y > previous.get(metric, 0)
                previous[metric] = y
            if not is_peak:
                assert float(bar.get("y")) == previous["completed"]
                assert bar.get("fill") == legend[metric][0].get("fill")
                if metric == "rejected_overload":
                    assert len(group.findall("{*}polyline")) >= 2
                x += float(bar.get("width"))
        assert x == pytest.approx(start + 50 * task_width)
    assert len(groups) == expected
