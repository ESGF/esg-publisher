import requests
from datetime import datetime, timezone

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


    def add_aggregate(self, aggtype, url, site):
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        value = {
            "href": url,
            "type": f"application/{aggtype}",
            "role": ["data", "virtual"],
            "description": "Kerchunk reference file for virtual aggregation",
            "alternate:name": site,
            "created": now,
            "updated": now,
            "protocol": "kerchunk",
        }

        if "reference_file" in self.stac_item.get("assets", {}):
            path = f"/assets/reference_file/alternate/{site}"
        else:
            path = f"/assets/reference_file"
        #    value["file:size"] =
        operations = [{
                    "op": "add",
                    "path": path,
                    "value": value
                    }]

        return operations

    def add_asset(self):
        """
        Add an asset to an existing STAC item

        - If asset already exists, can have the option of adding a replica instead automatically?
        """
        pass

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

    def add_replica(
            self, 
            rep_datanode: str, 
            template: str, 
            prefix: str, 
            replicas: dict[str,dict],
            rep_globus: str | None = None) -> list:
        
        assets = self.stac_item.get("assets", {})
        operations = []
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        # Specify replicas or replicate all to new node
        replicas = replicas or {n: {} for n in assets.keys()}

        # Replicate across multiple assets
        for name, asset in assets.items():

            # Only replicate specified entries
            if name not in replicas:
                continue

            # Only replicate to new datanode if existing item is not already at that node
            if asset.get("alternate:name") == rep_datanode:
                continue

            # Only replicate if not already replicated to the new datanode
            if rep_datanode in asset.get("alternate", {}):
                continue

            rep_path = asset.get("file:local_path")

            if name == "globus":
                if rep_globus is None:
                    self.publog.warning(
                        'Globus "origin_id" not provided, skipping replicating globus asset'
                    )
                    continue

                replicas[name]["href"] = (
                    f"https://app.globus.org/file-manager?"
                    f"origin_id={rep_globus}&origin_path=/{prefix}/{rep_path}"
                )

            if 'href' not in replicas[name]:
                if asset.get("type") == "application/netcdf":
                    replicas[name]["href"] = template.format(prefix, rep_path)
                else:
                    replicas[name]['href'] = asset.get('href').replace(asset['alternate:name'],rep_datanode)

                self.publog.warning(
                    'New replica href not user-defined, will use: ' + \
                    replicas[name]['href']
                )

            # Replicated asset 
            replica_asset = {
                "alternate:name": rep_datanode,
                "href": replicas[name]['href'],
                "description": asset.get("description"),
                "type": asset.get("type"),
                "roles": asset.get("roles", []),
                "created": asset.get("created"),
                "updated": now,
            }

            op = {
                "op": "add",
                "path": f"/assets/{name}/alternate/{rep_datanode}",
                "value": replica_asset,
            }
            operations.append(op)

        return operations