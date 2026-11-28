"""Shared strict wire conventions; preserve supplied strings without rewriting them."""

from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from pydantic_core import PydanticCustomError


class ContractModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        serialize_by_alias=True,
        extra="forbid",
        strict=True,
        allow_inf_nan=False,
        hide_input_in_errors=True,
    )


def nonblank(value: str) -> str:
    if not value.strip():
        raise PydanticCustomError("blank_text", "Supply nonblank text.")
    return value


Text = Annotated[str, Field(min_length=1), AfterValidator(nonblank)]
