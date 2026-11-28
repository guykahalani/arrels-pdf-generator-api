"""Template facts, unknown-value semantics, escaping, print settings and packaged assets."""

from html.parser import HTMLParser

import pytest
from pydantic import ValidationError

from app.rendering.template import DEMO_BRANDING, GuideBranding, render_guide_template
from scripts.demo_fixtures import load_catalog
from scripts.review_maps import review_document


class TemplateDOM(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.nodes, self.stack = [], []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        node = {"tag": tag, "attrs": dict(attrs), "text": ""}
        self.nodes.append(node)
        if tag not in {"meta", "br", "img", "link", "hr", "input"}:
            self.stack.append(node)

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1]["tag"] == tag:
            self.stack.pop()

    def handle_data(self, data):
        for node in self.stack:
            node["text"] += data

    def find(self, *, tag=None, cls=None):
        return [
            node
            for node in self.nodes
            if (tag is None or node["tag"] == tag)
            and (cls is None or cls in node["attrs"].get("class", "").split())
        ]


def render(document):
    return render_guide_template(document, branding=DEMO_BRANDING)


@pytest.mark.parametrize(
    "case",
    [
        case["id"]
        for case in load_catalog()["scenarios"]
        if case["expected"]["outcome"] == "selection"
    ],
)
def test_template_preserves_every_selected_public_detail_and_shared_number(case):
    document = review_document(case, "monochrome")
    original = document.model_dump_json()
    dom = TemplateDOM(render(document))
    source = [node["text"] for node in dom.find(cls="source")]
    numbers = [node["text"] for node in dom.find(cls="map-number")]
    expected_numbers = []
    for section in document.sections:
        assert section.title in [node["text"] for node in dom.find(tag="h2")]
        for entry in section.entries:
            expected_numbers.append(str(entry.map_number))
            for value in [
                entry.name,
                entry.location.address,
                entry.location.directions,
                entry.location.google_maps_url,
            ]:
                if value is not None:
                    assert value in source
            if entry.public_contact:
                for value in entry.public_contact.model_dump().values():
                    if value is not None:
                        assert value in source
            for service in entry.services:
                values = [
                    service.name,
                    service.schedule,
                    service.access_conditions,
                    service.observations,
                ]
                for extra in [service.appointment, service.women, service.pets]:
                    if extra:
                        values.extend(
                            value for value in extra.model_dump().values() if isinstance(value, str)
                        )
                for value in values:
                    if value is not None:
                        assert value in source
    assert numbers == expected_numbers
    assert document.model_dump_json() == original
    assert len(dom.find(cls="social-services")) == 1
    assert len(dom.find(cls="resource-entry")) == len(expected_numbers)
    assert not any(node["tag"] in {"script", "iframe", "img", "a"} for node in dom.nodes)
    assert all(
        node["attrs"].get("lang") == document.content_language for node in dom.find(cls="source")
    )


def test_demo_labels_date_no_match_notice_and_unambiguous_empty_map_slot():
    document = review_document("no-matches", "color")
    dom = TemplateDOM(render(document))
    text = dom.find(tag="body")[0]["text"]
    assert document.generation_date_label in text
    assert dom.find(tag="time")[0]["attrs"]["datetime"] == "2026-11-28"
    assert document.no_matches_notice in text
    assert document.summary.text in text
    assert "DATOS FICTICIOS" in text and "no oficial" in text
    assert "#nadiedurmiendoenlacalle" in text
    assert "VISTA DE PLANTILLA — MAPA PENDIENTE" in text
    assert "no implica" in text
    assert not any(node["tag"] in {"input", "form", "textarea"} for node in dom.nodes)
    assert [node["text"] for node in dom.find(tag="h2")][1:] == [document.sections[0].title]


@pytest.mark.parametrize("value,label", [(True, "Sí"), (False, "No"), (None, "No consta")])
def test_unknown_and_negative_access_notes_are_not_invented_or_conflated(value, label):
    from app.models.public import PublicAppointment, PublicPets, PublicWomen

    document = review_document("personalized", "color")
    section = document.sections[0]
    entry = section.entries[0]
    service = entry.services[0].model_copy(
        update={
            "appointment": PublicAppointment(required=value),
            "women": PublicWomen(dedicatedService=value),
            "pets": PublicPets(allowed=value),
        }
    )
    entry = entry.model_copy(update={"services": (service,)})
    section = section.model_copy(update={"entries": (entry,)})
    document = document.model_copy(update={"sections": (section,)})
    details = TemplateDOM(render(document)).find(cls="detail")
    for heading in [
        "Requiere cita previa",
        "Servicio específico para mujeres",
        "Se admiten animales de compañía",
    ]:
        match = next(node for node in details if heading in node["text"])
        assert match["text"].strip() == heading + label


def test_source_content_and_branding_are_escaped_instead_of_interpreted_as_html():
    document = review_document("personalized", "color")
    section = document.sections[0]
    entry = section.entries[0]
    payload = '<script src="https://example.org/private">& {{ 7 * 7 }}\nText català: ç à í'
    entry = entry.model_copy(update={"name": payload})
    section = section.model_copy(update={"entries": (entry,)})
    document = document.model_copy(update={"sections": (section,)})
    brand = DEMO_BRANDING.model_copy(update={"name": payload})
    text = render_guide_template(document, branding=brand)
    dom = TemplateDOM(text)
    assert payload in [node["text"] for node in dom.find(cls="source")]
    assert not dom.find(tag="script")
    assert "{{ 7 * 7 }}" in text and "&lt;script" in text


def test_branding_is_explicit_configurable_and_cannot_inject_css():
    brand = GuideBranding(
        name="Prueba",
        title="Guía de prueba",
        slogan="Texto",
        accentColor="#123456",
        demonstration=True,
    )
    text = render_guide_template(review_document("full", "color"), branding=brand)
    assert "Guía de prueba" in text and "--brand-accent: #123456" in text
    for color in ["red; background:url(https://example.org)", "#fff", "</style>"]:
        with pytest.raises(ValidationError):
            GuideBranding(name="A", title="B", slogan="C", accentColor=color, demonstration=True)
    for document, branding in [({}, DEMO_BRANDING), (review_document("full", "color"), {})]:
        with pytest.raises(TypeError):
            render_guide_template(document, branding=branding)


def test_print_settings_local_fonts_and_absence_of_private_metadata():
    text = render(review_document("full", "monochrome"))
    assert "size: A4 portrait; margin: 14mm" in text
    assert "font-size: 11.5pt" in text and "overflow-wrap: anywhere" in text
    assert "data:font/ttf;base64," in text
    assert '<body class="monochrome demonstration"' in text
    for value in [
        "organizationId",
        "publicationStatus",
        "directAccess",
        "sourceUpdatedAt",
        "recipient",
    ]:
        assert value not in text
