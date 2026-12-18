import requests
from datetime import datetime, timezone
import yaml

from esgcet.util import logger

from esgf_core_utils.models.aggregation_assets import (
    ASSET_AGG_DESCRIPTIONS,
    ASSET_AGG_MIMETYPES,
    ASSET_AGG_PROTOCOLS,
    AGGREGATED_ASSETS
)

from esgcet.util.get_size_remote_file import get_size

log = logger.ESGPubLogger()

class ESGSTACItem:
    """
    Container class for the item with Methods to add Assets
    """

    def __init__(self, item_id: str, collection: str, stac_api: str | None = None, si: dict | None = None):
        # Store the STAC item, even if None
        # Callers should check si before creating ESGSTACItem
        self.item_id = item_id
        self.collection = collection

        self.stac_api = stac_api
        self._si = si

    @property
    def stac_item(self) -> str:
        if self._si is not None:
            return self._si

        if not self.stac_api:
            raise ValueError(
                'No connection to remote STAC item'
            )

        resp = requests.get(f'{self.stac_api}/collections/{self.collection}/items/{self.item_id}')
        resp.raise_for_status()
        return resp.json()

    @property
    def exists(self) -> bool:
        resp = requests.get(f'{self.stac_api}/collections/{self.collection}/items/{self.item_id}')
        return str(resp.status_code) == "200"

    def add_link(self, href: str, type: str, rel: str, title: str | None = None):
        """
        Add a link to an item.
        """
        op = {
            'op': 'add',
            'path': '/links/-',
            'value':{
                'href':href,
                'rel': rel,
                'type': type,
            }
        }
        if title is not None:
            op['value']['title'] = title
        return [op]
        
    def remove_aggregate(self, aggtypes: str | list | None = None, site: str | None = None) -> list:

        if aggtypes is None:
            aggtypes = list(ASSET_AGG_DESCRIPTIONS.keys())

        if not isinstance(aggtypes, list):
            aggtypes = [aggtypes]

        path = None

        located = False
        for aggtype in aggtypes:
            if aggtype not in self.stac_item.get("assets", {}):
                continue

            if located:
                raise ValueError(
                    'Unable to remove unspecified aggregation assets where '
                    'multiple assets are present.'
                )
            
            located = True
            if site in self.stac_item["assets"][aggtype].get("alternate", {}):
                path = f"/assets/{aggtype}/alternate/{site}"
            else:
                path = f"/assets/{aggtype}"

        if path is not None:
            return [{
                "op": "remove",
                "path": path
            }]
        return []

    def add_aggregate(self, aggtype: str, url: str, site: str) -> list:

        existing_template = self.stac_item.get('assets',{}).get(aggtype,{})

        if aggtype not in AGGREGATED_ASSETS:
            raise ValueError(
                f'Asset label "{aggtype}" not supported - must be one of: '
                f'{", ".join(AGGREGATED_ASSETS)}'
            )

        description = ASSET_AGG_DESCRIPTIONS.get(
            aggtype,"Kerchunk reference file for virtual aggregation")

        aggmime = ASSET_AGG_MIMETYPES.get(
            aggtype,'kerchunk')


        # Sets the protocol to use for the url
        for protocol in ASSET_AGG_PROTOCOLS:
            if protocol in url:
                break

        # Override for kerchunk parquet stores
        if aggtype == 'kerchunk' and 'parq' in url:
            protocol = 'kerchunk'

        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        value = {
            "href": url,
            "type": aggmime,
            "roles": ["virtual"],
            "description": description,
            "alternate:name": site,
            "created": existing_template.get('created',None) or now,
            "updated": now,
            "protocol": protocol,
        }

        # Determine what to do about alternate assets if the asset is already there?
        
        # if aggtype in self.stac_item.get("assets", {}):
        #     path = f"/assets/{aggtype}/alternate/{site}"
        # else:
        #     path = f"/assets/{aggtype}"
        path = f"/assets/{aggtype}"

        size = get_size(url)
        if size is not None:
            value["file:size"] = size

        ops = [{
            "op": "add",
            "path": path,
            "value": value
        }]

        if not any('aggregated_assets' in ext
            for ext in self.stac_item.get('stac_extensions',[])):
            ops.append({
                "op":"add",
                "path":"/stac_extensions/-",
                "value":"https://esgf.github.io/stac-transaction-api/aggregated_assets/v1.0.0/schema.json"
            })

        return ops

    def remove_asset(self, asset_id: str, rep_datanode: str | None = None) -> list:
        """
        Create operation to remove an asset.
        """

        if rep_datanode is not None:
            return [{
                'op': 'remove',
                'path': f'/assets/{asset_id}/alternate/{rep_datanode}'
            }]

        return [{
            'op': 'remove',
            'path': f'/assets/{asset_id}'
        }]

    def add_replica(self, rep_datanode, template, prefix, rep_globus=""):
        assets = self.stac_item.get("assets", {})
        operations = []
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")        
        for name, asset in assets.items():

            if name == "reference_file" or name in AGGREGATED_ASSETS:
                continue

            if asset.get("alternate:name") == rep_datanode:
                continue

            if rep_datanode in asset.get("alternate", {}):
                continue

            replica_asset = {
                "description": asset.get("description"),
                "type": asset.get("type"),
                "roles": asset.get("roles", []),
                "alternate:name": rep_datanode,
                "created": asset.get("created"),
                "updated": now,
            }
            rep_path = "TEST/PATH"
            rep_path = asset.get("file:local_path", rep_path)

            if name == "globus":
                if not rep_globus:
                    continue
                replica_asset["href"] = (
                    f"https://app.globus.org/file-manager?"
                    f"origin_id={rep_globus}&origin_path=/{prefix}/{rep_path}"
                )

            elif asset.get("type") == "application/netcdf":
                replica_asset["href"] = template.format(prefix, rep_path)
            op = {
                "op": "add",
                "path": f"/assets/{name}/alternate/{rep_datanode}",
                "value": replica_asset,
            }
            operations.append(op)

        return operations