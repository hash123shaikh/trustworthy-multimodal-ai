"""The folder guide stays true: links resolve, and every stage has a contract that names real scripts."""
import re
from pathlib import Path

import pytest

from tmai.config import ROOT

SKIP = {"cache", "runs", "external", "labelling", ".git", "archive", ".pytest_cache"}
PAGES = [p for p in ROOT.rglob("*.md") if not SKIP & set(p.relative_to(ROOT).parts)]
STAGES = sorted((ROOT / "experiments").glob("0*"))


@pytest.mark.parametrize("page", PAGES, ids=lambda p: str(p.relative_to(ROOT)))
def test_links_resolve(page):
    links = re.findall(r"\]\((?!https?:|#|mailto:)([^)#\s]+)", page.read_text())
    assert not [x for x in links if not (page.parent / x).exists()]


@pytest.mark.parametrize("stage", STAGES, ids=lambda p: p.name)
def test_stage_contract(stage):
    text = (stage / "README.md").read_text()
    assert all(h in text for h in ("One job:", "## Inputs", "## Run", "## Outputs", "## Check"))
    named = set(re.findall(r"experiments/[\w/]+\.py", text))
    assert named and all((ROOT / n).exists() for n in named)
    assert {f"experiments/{stage.name}/{p.name}" for p in stage.glob("*.py")} <= named
    assert f"{stage.name}/README.md" in (ROOT / "experiments" / "README.md").read_text()


def test_script_paths_in_code_and_docs_exist():
    files = PAGES + [p for d in ("tmai", "experiments") for p in (ROOT / d).rglob("*.py")]
    named = {n for p in files for n in re.findall(r"(?:experiments|scripts|tmai)/[\w/]+\.(?:py|yaml)", p.read_text())}
    assert not [n for n in sorted(named) if not (ROOT / Path(n)).exists()]


def test_imports_between_stages_are_declared():
    """A stage that uses another stage's script must put that folder on the path itself."""
    home = {p.stem: p.parent.name for s in STAGES for p in s.glob("*.py")}
    for s in STAGES:
        for p in s.glob("*.py"):
            text = p.read_text()
            for name in re.findall(r"^\s*(?:from|import) (\w+)", text, re.M):
                assert home.get(name, s.name) == s.name or f'"{home[name]}"' in text, f"{p.name} imports {name}"


def test_pipeline_file_names_real_scripts_and_never_the_external_test():
    text = (ROOT / "dvc.yaml").read_text()
    named = set(re.findall(r"experiments/[\w/]+\.py", text))
    assert named and all((ROOT / n).exists() for n in named) and "06_external" not in text.replace("(stage 06)", "") and "external.py" not in text
    assert text.count("cache: false\n") == text.count("persist: true") == len(re.findall(r"(?m)^ +- \S+:$", text))  # nothing is copied or deleted


def test_docker_image_cannot_take_patient_data():
    lines = (ROOT / ".dockerignore").read_text().split("\n")
    assert lines[1] == "*" and not {"!cache", "!runs", "!external", "!labelling"} & set(lines)


def slug(title: str) -> str:
    return re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-")


@pytest.mark.parametrize("page", PAGES, ids=lambda p: str(p.relative_to(ROOT)))
def test_links_to_sections_resolve(page):
    for target, part in re.findall(r"\]\((?!https?:|mailto:)([^)#\s]*)#([^)\s]+)\)", page.read_text()):
        text = re.sub(r"```.*?```", "", (page.parent / target if target else page).read_text(), flags=re.S)
        assert part in {slug(t) for t in re.findall(r"(?m)^#+ (.+)$", text)}, f"{target}#{part}"


GUIDED = ["", "docs", "docs/architecture", "docs/study", "docs/results", "experiments", "experiments/configs", "web", "web/data", "tests", "notebooks", "scripts",
          "requirements", ".claude", "tmai", *(str(p.relative_to(ROOT)) for p in STAGES),
          *(str(p.parent.relative_to(ROOT)) for p in (ROOT / "tmai").glob("*/__init__.py"))]


@pytest.mark.parametrize("folder", GUIDED)
def test_every_folder_has_a_guide_that_links_onwards(folder):
    text = (ROOT / folder / "README.md").read_text()
    assert not folder or "Up: [" in text
    if folder.startswith("tmai/"):
        assert all(f"({p.name})" in text for p in (ROOT / folder).glob("*.py") if p.name != "__init__.py")


def test_models_named_in_the_readme_are_the_ones_in_the_code():
    code = "".join(p.read_text() for d in ("tmai", "experiments") for p in (ROOT / d).rglob("*.py"))
    named = set(re.findall(r"huggingface\.co/([\w.-]+/[\w.-]+)", (ROOT / "README.md").read_text()))
    assert len(named) == 6
    for m in named:
        assert m in code or re.sub("Article|Query", "{side.capitalize()}", m) in code, m


def test_version_is_the_same_everywhere():
    v = re.search(r'(?m)^version = "(.+)"', (ROOT / "pyproject.toml").read_text())[1]
    assert f"Version {v}" in (ROOT / "README.md").read_text() and f"version: {v}" in (ROOT / "CITATION.cff").read_text()


def test_no_disclaimer_banner():
    """The owner asked for this wording to stay out. The original brief and archived plans are kept as written."""
    pages = [p for p in PAGES if p.name != "RESEARCH_BRIEF.md"] + [ROOT / "web" / "index.html", ROOT / "tmai" / "app" / "main.py"]
    assert not [p for p in pages if re.search(r"not for clinical use|research software|research only", p.read_text(), re.I)]


@pytest.mark.parametrize("page", PAGES, ids=lambda p: str(p.relative_to(ROOT)))
def test_pictures_exist_and_say_what_they_show(page):
    text = page.read_text()
    assert not [x for x in re.findall(r'(?:src|srcset)="(?!https?:)([^"]+)"', text) if not (page.parent / x).exists()]
    assert all(re.search(r'alt="[^"]{12,}"', tag) for tag in re.findall(r"<img [^>]*>", text))
    assert text.count("<details>") == text.count("</details>") == text.count("<summary>")


def test_figures_match_the_study():
    """Run scripts/draw_figures.py after a change in the results."""
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import draw_figures as f
    for name, svg in f.draw().items():
        assert (f.OUT / name).read_text() == svg, name
    assert sum(f.counts("joint")) == sum(f.counts("confidence")) == 410
