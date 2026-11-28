"""Document the manually bounded JSON decoder using the canonical request model."""

from fastapi import FastAPI

from app.models.guides import GenerateGuideRequest


def configure_openapi(app: FastAPI):
    original = app.openapi

    def openapi():
        schema = original()
        request = GenerateGuideRequest.model_json_schema(
            by_alias=True, ref_template="#/components/schemas/{model}"
        )
        components = schema.setdefault("components", {}).setdefault("schemas", {})
        components.update(request.pop("$defs", {}))
        components["GenerateGuideRequest"] = request
        schema["paths"]["/v1/guides/validate"]["post"]["requestBody"] = {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {"$ref": "#/components/schemas/GenerateGuideRequest"}
                }
            },
        }
        return schema

    app.openapi = openapi
