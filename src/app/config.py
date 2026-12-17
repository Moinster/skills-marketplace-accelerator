"""Runtime settings, read once from environment variables (see docs/configuration.md)."""
from __future__ import annotations

import os
from dataclasses import dataclass


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _list(value: str | None) -> tuple[str, ...]:
    if not value:
        return ()
    return tuple(v.strip().lower() for v in value.replace(";", ",").split(",") if v.strip())


@dataclass(frozen=True)
class Settings:
    product_name: str = "Skills Marketplace"
    org_name: str = "Contoso"
    brand_color: str = "#8a3ffc"
    logo_url: str = ""
    auth_mode: str = "entra"          # "entra" (production) or "dev" (local only)
    tenant_id: str = ""
    client_id: str = ""
    store: str = "memory"             # "memory", "file" or "cosmos"
    data_file: str = "./.data/marketplace.json"
    cosmos_endpoint: str = ""
    cosmos_database: str = "marketplace"
    seed_sample_data: bool = True
    initial_admins: tuple[str, ...] = ()
    graph_group_lookup: bool = False
    allow_admin_self_approval: bool = True
    max_package_bytes: int = 1_000_000
    public_base_url: str = ""
    dev_default_user: str = "admin@contoso.dev"

    @property
    def api_scope(self) -> str:
        return f"api://{self.client_id}/access_as_user" if self.client_id else ""

    @property
    def authority(self) -> str:
        return f"https://login.microsoftonline.com/{self.tenant_id}" if self.tenant_id else ""


def running_in_cloud(env=os.environ) -> bool:
    return any(env.get(k) for k in ("CONTAINER_APP_NAME", "WEBSITE_SITE_NAME", "CONTAINER_APP_REVISION"))


def load_settings(env=os.environ) -> Settings:
    s = Settings(
        product_name=env.get("PRODUCT_NAME", Settings.product_name),
        org_name=env.get("ORG_NAME", Settings.org_name),
        brand_color=env.get("BRAND_COLOR", Settings.brand_color),
        logo_url=env.get("LOGO_URL", ""),
        auth_mode=env.get("AUTH_MODE", "entra").strip().lower(),
        tenant_id=env.get("ENTRA_TENANT_ID", ""),
        client_id=env.get("ENTRA_CLIENT_ID", ""),
        store=env.get("STORE", "cosmos" if env.get("COSMOS_ENDPOINT") else "memory").strip().lower(),
        data_file=env.get("DATA_FILE", Settings.data_file),
        cosmos_endpoint=env.get("COSMOS_ENDPOINT", ""),
        cosmos_database=env.get("COSMOS_DATABASE", Settings.cosmos_database),
        seed_sample_data=_bool(env.get("SEED_SAMPLE_DATA"), True),
        initial_admins=_list(env.get("INITIAL_ADMINS")),
        graph_group_lookup=_bool(env.get("GRAPH_GROUP_LOOKUP"), False),
        allow_admin_self_approval=_bool(env.get("ALLOW_ADMIN_SELF_APPROVAL"), True),
        max_package_bytes=int(env.get("MAX_PACKAGE_BYTES", Settings.max_package_bytes)),
        public_base_url=env.get("PUBLIC_BASE_URL", "").rstrip("/"),
        dev_default_user=env.get("DEV_DEFAULT_USER", Settings.dev_default_user),
    )
    if s.auth_mode not in {"entra", "dev"}:
        raise RuntimeError("AUTH_MODE must be 'entra' or 'dev'")
    if s.auth_mode == "dev" and running_in_cloud(env):
        # Dev sign-in trusts a header. Never allow it on a hosted deployment.
        raise RuntimeError("AUTH_MODE=dev is for local use only and is refused in Azure.")
    if s.auth_mode == "entra" and not (s.tenant_id and s.client_id):
        raise RuntimeError("ENTRA_TENANT_ID and ENTRA_CLIENT_ID are required when AUTH_MODE=entra.")
    return s
