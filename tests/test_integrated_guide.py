"""Map/directory integration and explicit failure before a misleading complete guide."""

import pytest

from app.geography.coordinates import GeographyError
from app.rendering import template
from app.rendering.template import DEMO_BRANDING, GuideLayoutError, render_guide_html
from scripts.demo_fixtures import load_catalog
from scripts.review_maps import review_document
from tests.test_template import TemplateDOM


@pytest.mark.parametrize(
    "case",
    [
        case["id"]
        for case in load_catalog()["scenarios"]
        if case["expected"]["outcome"] == "selection"
    ],
)
def test_integrated_guide_has_exact_map_numbers_and_references_for_selected_entries(case):
    document = review_document(case, "monochrome")
    before = document.model_dump_json()
    text = render_guide_html(document, branding=DEMO_BRANDING)
    dom = TemplateDOM(text)
    markers = [node for node in dom.nodes if "data-map-number" in node["attrs"]]
    assert sorted(int(node["attrs"]["data-map-number"]) for node in markers) == list(
        range(1, len(document.locations) + 1)
    )
    assert len(dom.find(cls="map-number")) == sum(len(s.entries) for s in document.sections)
    ids = [node["attrs"]["id"] for node in dom.nodes if "id" in node["attrs"]]
    assert len(ids) == len(set(ids))
    for node in dom.find(tag="a"):
        assert node["attrs"]["href"].startswith("#")
        assert node["attrs"]["href"][1:] in ids
    assert len(dom.find(tag="thead")) == len(dom.find(cls="resource-entry"))
    assert len(dom.find(tag="svg")) == len(dom.find(cls="atlas-panel")) > 0
    assert all(node["attrs"]["width"] == "180mm" for node in dom.find(tag="svg"))
    assert "MAPA PENDIENTE" not in text and not dom.find(cls="draft-notice")
    assert "counter(page)" in text and "counter(pages)" in text
    assert len(dom.find(tag="script")) == 1
    assert document.model_dump_json() == before


def test_integrated_guide_source_fields_remain_plain_text_inside_controlled_maps_and_tables():
    document = review_document("personalized", "color")
    payload = '</script><script src="https://example.org/private">{{ 1 + 1 }}</script>'
    item = document.locations[0]
    document = document.model_copy(
        update={
            "locations": tuple(
                loc.model_copy(update={"name": payload})
                if loc.resource_id == item.resource_id
                else loc
                for loc in document.locations
            ),
            "sections": tuple(
                section.model_copy(
                    update={
                        "entries": tuple(
                            entry.model_copy(update={"name": payload})
                            if entry.resource_id == item.resource_id
                            else entry
                            for entry in section.entries
                        )
                    }
                )
                for section in document.sections
            ),
        }
    )
    text = render_guide_html(document, branding=DEMO_BRANDING)
    dom = TemplateDOM(text)
    assert len(dom.find(tag="script")) == 1
    assert not dom.find(tag="script")[0]["attrs"].get("src")
    assert payload in [node["text"] for node in dom.find(cls="source")]
    assert "&lt;/script&gt;" in text


@pytest.mark.parametrize("mismatch", ["number", "location", "name", "unlisted", "unused"])
def test_inconsistent_composition_cannot_embed_maps(monkeypatch, mismatch):
    document = review_document("personalized", "color")
    item = document.locations[0]
    updates = {
        "number": {"map_number": 999},
        "location": {
            "location": item.location.model_copy(update={"latitude": item.location.latitude + 0.01})
        },
        "name": {"name": "CHANGED_PRIVATE_SENTINEL"},
        "unlisted": {"resource_id": "unlisted"},
    }
    if mismatch == "unused":
        document = document.model_copy(update={"sections": ()})
    else:
        locations = (item.model_copy(update=updates[mismatch]), *document.locations[1:])
        document = document.model_copy(update={"locations": locations})

    def unexpected(*args):
        pytest.fail("Maps must not be rendered for inconsistent directory facts")

    monkeypatch.setattr(template, "render_guide_maps", unexpected)
    with pytest.raises(GuideLayoutError) as caught:
        render_guide_html(document, branding=DEMO_BRANDING)
    assert caught.value.issue.code == "DOCUMENT_MAP_MISMATCH"
    assert "PRIVATE_SENTINEL" not in str(caught.value)


def test_map_dependency_failure_propagates_instead_of_using_a_placeholder(monkeypatch):
    def unavailable(*args):
        raise GeographyError("GEOGRAPHY_ASSET_UNAVAILABLE", "Restore required geography.")

    monkeypatch.setattr(template, "render_guide_maps", unavailable)
    with pytest.raises(GeographyError) as caught:
        render_guide_html(review_document("personalized", "color"), branding=DEMO_BRANDING)
    assert caught.value.issue.code == "GEOGRAPHY_ASSET_UNAVAILABLE"


def test_integrated_rendering_requires_explicit_validated_models():
    with pytest.raises(TypeError):
        render_guide_html({}, branding=DEMO_BRANDING)
    with pytest.raises(TypeError):
        render_guide_html(review_document("full", "color"), branding={})
