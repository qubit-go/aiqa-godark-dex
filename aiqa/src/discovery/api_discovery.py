"""
API Discovery Engine for AIQA.
Extracts, catalogs, and validates OpenAPI and WebSocket contracts.
"""

from typing import Dict, List, Any
from aiqa.src.knowledge.models import APIContract, ModuleProfile


class APIDiscovery:
    """Catalogs and extracts API surfaces across all discovered modules."""

    def __init__(self, profiles: Dict[str, ModuleProfile]):
        self.profiles = profiles

    def get_all_apis(self) -> List[APIContract]:
        """Returns flat list of all API contracts across modules."""
        apis = []
        for profile in self.profiles.values():
            apis.extend(profile.apis)
        return apis

    def get_module_apis(self, module_id: str) -> List[APIContract]:
        """Returns API contracts for a specific module."""
        profile = self.profiles.get(module_id)
        return profile.apis if profile else []

    def export_openapi_spec(self) -> Dict[str, Any]:
        """Generates an OpenAPI 3.0 specification dict from discovered contracts."""
        spec = {
            "openapi": "3.0.3",
            "info": {
                "title": "GoDark Crypto Exchange Canonical API",
                "version": "1.0.0",
                "description": "Generated canonical API contracts discovered from module specifications."
            },
            "servers": [
                {"url": "https://api.godark-dex.com", "description": "Production Edge Gateway"},
                {"url": "wss://api.godark-dex.com", "description": "Authenticated Trading WebSocket"}
            ],
            "paths": {},
            "components": {
                "securitySchemes": {
                    "BearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
                }
            }
        }

        for api in self.get_all_apis():
            if api.websocket:
                continue  # WebSocket actions documented in asyncapi/ws section
            path = api.endpoint
            method = api.method.lower()
            if path not in spec["paths"]:
                spec["paths"][path] = {}

            spec["paths"][path][method] = {
                "summary": api.description,
                "parameters": [
                    {
                        "name": p.name,
                        "in": p.location,
                        "required": p.required,
                        "schema": {"type": p.type}
                    }
                    for p in api.parameters if p.location in ["query", "path", "header"]
                ],
                "responses": {
                    "200": {"description": "Successful response"},
                    "400": {"description": "Validation or syntax error"},
                    "401": {"description": "Missing or invalid token"},
                    "403": {"description": "Permission denied / scope restriction"}
                }
            }
            if api.auth_required:
                spec["paths"][path][method]["security"] = [{"BearerAuth": []}]

        return spec
