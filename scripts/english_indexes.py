"""Rebuild reader indexes from English chapters with numbered exhibits and references."""

import argparse
import re
from collections import defaultdict
from pathlib import Path

from book_catalog import relocated_links, without_code

EN = Path(__file__).resolve().parents[1] / "docs/en"


def lead_author(entry):
    """Extract the printed lead name, keeping organizational names intact."""
    text = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", entry).strip("* ")
    if text.startswith("Carlos E. Jimenez,"):
        return "Jimenez C E"
    match = re.match(r"^([\w’'-]+), ((?:[A-Z]\. *)+)", text)
    if match:
        return match[1] + " " + " ".join(re.findall(r"[A-Z]", match[2]))
    # A period inside a dotted abbreviation such as U.S. does not end the name.
    name = re.split(r", | \(|(?<!\b[A-Z]\.[A-Z])\. | & | \*| \[", text, 1)[0].strip(" .*")
    name = re.sub(r" et al$", "", name)
    compact = re.fullmatch(r"([\w’'-]+) ([A-Z]{2,3})", name)
    if compact:
        return compact[1] + " " + " ".join(compact[2])
    return name


def generate():
    figures = ["# Figures and Tables", ""]
    references = ["# Reference Index", "",
                  "Numbers follow each chapter’s bibliography. Select a number to return to the entry.", ""]
    names = defaultdict(list)
    topics = defaultdict(list)
    spellings = {}
    preface = (EN / "preface.md").read_text(encoding="utf-8")
    if 'id="fig-fm-1"' in preface:
        figures.extend(["[Fig. FM-1](preface.md#fig-fm-1) The nine parts of the handbook and the agent execution cycle", ""])
    for path in sorted(EN.glob("part*/ch*.md")):
        source = path.read_text(encoding="utf-8")
        if "Writing scaffold:" in source:
            continue
        text = without_code(source)
        number = int(path.name[2:4])
        target = path.relative_to(EN).as_posix()
        heading = re.search(r"^# (.+)", text, re.M)[1]
        section = [f"## [{heading}]({target})", ""]
        figures.extend(section)
        references.extend(section)
        figures.extend(["| Item | Caption |", "| --- | --- |"])
        seen = set()
        for kind, index, title in re.findall(
                rf"^\*\*(Fig\.|Figure|Table) {number}\.(\d+)\*\*\s+(.+)", text, re.M):
            key = "tab" if kind == "Table" else "fig"
            anchor = f"{key}-{number}-{index}"
            caption = relocated_links(title, target).replace("|", r"\|")
            figures.append(f"| [{kind} {number}.{index}]({target}#{anchor}) | {caption} |")
            seen.add(anchor)
        figures.append("")
        for index, entry in re.findall(r"^\[(\d+)\] (.+)", text, re.M):
            anchor = f"ref-{number}-{index}"
            references.extend([f"[[{index}]({target}#{anchor})] {relocated_links(entry, target)}", ""])
            names[lead_author(entry)].append(f"[{number}.{index}]({target}#{anchor})")
            seen.add(anchor)
        anchors = re.findall(r'<a id="((?:ref|fig|tab)-\d+-\d+)"></a>', text)
        if not anchors or len(anchors) != len(seen) or set(anchors) != seen:
            raise ValueError(f"{path.name}: check labels and anchors {set(anchors) ^ seen}")
        keywords = re.search(r"^(?:## Keywords|\*\*Keywords:\*\*)\s+(.+)", source, re.M | re.I)
        if not keywords:
            raise ValueError(f"{path.name}: missing keywords")
        for term in re.split(r"[,;·]", keywords[1]):
            term = term.strip(" .*")
            if term:
                topics[spellings.setdefault(term.casefold(), term)].append(f"[{number}]({target})")

    def index(title, intro, items):
        lines = [f"# {title}", "", intro, "", "| Entry | Locations |", "| --- | --- |"]
        for term in sorted(items, key=str.casefold):
            lines.append(f"| {term} | {', '.join(items[term])} |")
        return lines

    pages = {
        "figures_tables": figures,
        "reference_index": references,
        "name_index": index("Name and Organization Index",
                            "Each entry identifies the first author or issuing body. "
                            "Location 12.3 denotes Chapter 12, reference 3.", names),
        "topic_index": index("Subject Index", "Chapter keywords link to the corresponding discussions.", topics),
    }
    return {EN / f"{key}.md": "\n".join(lines).rstrip() + "\n" for key, lines in pages.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for page, content in generate().items():
        if args.write:
            page.write_text(content, encoding="utf-8")
        elif page.read_text(encoding="utf-8") != content:
            raise SystemExit(f"Stale index: {page.name}. Run scripts/english_indexes.py --write")
