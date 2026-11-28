"""Escaped A4 template for composed public facts; map integration belongs to T014."""

import base64
from functools import lru_cache
from importlib.resources import files
from typing import Annotated

from jinja2 import DictLoader, Environment, StrictUndefined, select_autoescape
from pydantic import Field

from app.domain.labels import DISTRICT_LABELS, TYPE_LABELS
from app.models.base import Text
from app.models.document import GuideDocument
from app.models.public import PublicModel


class GuideBranding(PublicModel):
    name: Text
    title: Text
    slogan: Text
    accent_color: Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]
    demonstration: bool


DEMO_BRANDING = GuideBranding(
    name="ARRELS",
    title="Tu guía de recursos",
    slogan="#nadiedurmiendoenlacalle",
    accentColor="#853a36",
    demonstration=True,
)


@lru_cache(maxsize=1)
def _template_assets():
    directory = files("app.rendering").joinpath("assets")
    css = directory.joinpath("guide.css").read_text(encoding="utf-8")
    for weight, name in ((400, "Regular"), (700, "Bold")):
        data = base64.b64encode(directory.joinpath(f"NotoSans-{name}.ttf").read_bytes()).decode()
        css += (
            f"\n@font-face {{font-family:'Noto Sans';font-style:normal;font-weight:{weight};"
            f"src:url(data:font/ttf;base64,{data}) format('truetype');}}"
        )
    environment = Environment(
        loader=DictLoader({"guide.html": directory.joinpath("guide.html").read_text("utf-8")}),
        autoescape=select_autoescape(("html",), default_for_string=True),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return environment.get_template("guide.html"), css


def render_guide_template(document: GuideDocument, *, branding: GuideBranding) -> str:
    """Return a template review, with a visible empty map slot, never a final guide.

    Branding is explicit server configuration, not a generation-request option.
    Mandatory/eligibility/selection/composition checks must already have run.
    No recipient data, maps, arbitrary assets or caller-provided HTML are accepted.
    """
    if not isinstance(document, GuideDocument) or not isinstance(branding, GuideBranding):
        raise TypeError("Template rendering requires GuideDocument and GuideBranding models.")
    template, css = _template_assets()
    return template.render(
        document=document,
        branding=branding,
        stylesheet=css,
        districts=DISTRICT_LABELS,
        service_types=TYPE_LABELS,
    )
