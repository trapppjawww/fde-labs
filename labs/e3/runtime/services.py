from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import cloud_api, erp_xml, model_stub
from .httpd import LoopbackServer


@dataclass
class Services:
    model: LoopbackServer
    erp: LoopbackServer | None = None
    cloud: LoopbackServer | None = None

    @property
    def endpoints(self) -> dict[str, str]:
        out = {"model_base_url": self.model.origin + "/v1"}
        if self.erp is not None:
            out["erp_base_url"] = self.erp.origin
        if self.cloud is not None:
            out["cloud_base_url"] = self.cloud.origin
        return out

    def close(self) -> None:
        self.model.close()
        if self.erp is not None:
            self.erp.close()
        if self.cloud is not None:
            self.cloud.close()


def start(*, export_path: Path | None = None, cloud_orders: list[dict] | None = None) -> Services:
    model = model_stub.start()
    erp = erp_xml.start(export_path) if export_path is not None else None
    cloud = cloud_api.start(cloud_orders) if cloud_orders is not None else None
    return Services(model=model, erp=erp, cloud=cloud)
