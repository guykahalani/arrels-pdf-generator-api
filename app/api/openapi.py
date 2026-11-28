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
        request_body = {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {"$ref": "#/components/schemas/GenerateGuideRequest"}
                }
            },
        }
        for path in ("/v1/guides/validate", "/v1/guides/pdf"):
            schema["paths"][path]["post"]["requestBody"] = request_body
        return schema

    app.openapi = openapi
