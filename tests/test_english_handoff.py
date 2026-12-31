"""Check the English edition without requiring local publishing materials."""
from pathlib import Path
import re
from xml.etree import ElementTree

EN = Path(__file__).resolve().parents[1] / "docs/en"


def test_english_figure_text():
    for number in (9, 10, 11, 12, 13, 31, 32):
        chapter = next(EN.glob(f"part*/ch{number:02}_*.md"))
        body = chapter.read_text(encoding="utf-8").split("## References\n")[0]
        images = re.findall(r"!\[[^\]]+\]\(([^)]+\.svg)\)", body)
        expected = 3 if number in (9, 13) else 2
        assert len(images) == len(set(images)) == expected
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
