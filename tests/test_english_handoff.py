"""Check the English edition without requiring local publishing materials."""
from pathlib import Path
import re
from xml.etree import ElementTree

EN = Path(__file__).resolve().parents[1] / "docs/en"


def test_english_figure_text_and_citations():
    for number in (9, 10, 11, 12, 13, 31, 32):
        chapter = next(EN.glob(f"part*/ch{number:02}_*.md"))
        body, refs = chapter.read_text(encoding="utf-8").split("## References\n")
        assert body.startswith(f"# Chapter {number}:")
        labels = re.findall(r"^\[(\d+)\] ", refs, re.M)
        assert labels and labels == [str(i) for i in range(1, len(labels) + 1)]
        anchors = re.findall(r'<a id="(ref-\d+-\d+)"></a>', refs)
        assert anchors == [f"ref-{number}-{label}" for label in labels]
        citations = re.findall(r"\[(\d+)\]\(#(ref-\d+-\d+)\)", body)
        assert {key for _, key in citations} == set(anchors)
        assert all(key == f"ref-{number}-{label}" for label, key in citations)
        images = re.findall(r"!\[[^\]]+\]\(([^)]+\.svg)\)", body)
        assert len(images) == len(set(images)) == 2
        for image in images:
            svg = ElementTree.parse(chapter.parent / image)
            assert not re.search(r"[\u4e00-\u9fff]", "".join(svg.getroot().itertext())), image


def test_english_index_links_resolve():
    for page in ("figures_tables", "reference_index", "topic_index", "name_index"):
        content = (EN / f"{page}.md").read_text(encoding="utf-8")
        targets = re.findall(r"\]\(((?:part\d+/|preface)[^)]*\.md(?:#[^)]*)?)\)", content)
        assert targets
        pages = {}
        for target in targets:
            filename, _, fragment = target.partition("#")
            if filename not in pages:
                pages[filename] = (EN / filename).read_text(encoding="utf-8")
            if fragment:
                assert f'id="{fragment}"' in pages[filename], target
