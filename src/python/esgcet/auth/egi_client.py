import os
import json
from esgcet import __version__
from esgcet.util import logger
from esgcet.util.egi_oauth2_device_flow import EGIConf, OAuthDeviceFlowPKCE
import requests
from typing import Any

log = logger.ESGPubLogger()


class EGITransactionClient:
    """EGI Transaction client for publishing ESGF items."""

    def __init__(self, 
                 stac_config: dict, 
                 verbose: bool = False, silent: bool = False,
                 dry_run: bool = False, save_stac: bool = False,
                 client_label: str = 'esgvoc_publisher'):

        self.dry_run   = dry_run
        self.save_stac = save_stac

        self.client_label = client_label

        self.publog = log.return_logger(client_label, silent, verbose)

        self.egi_conf = EGIConf(**stac_config['stac_transaction_api'])
        self.stac_api = self.egi_conf.base_url

        token_storage_file = stac_config.get("token_storage_file")

        self.headers = {
            "User-Agent": f"{self.client_label}/{__version__}",
            "Content-Type": "application/json-patch+json",
        }

        self.auth = OAuthDeviceFlowPKCE(
            client_id=self.egi_conf.client_id,
            client_secret=self.egi_conf.client_secret,
            device_endpoint=self.egi_conf.device_endpoint,
            token_endpoint=self.egi_conf.token_endpoint,
            scope_endpoint=self.egi_conf.scope_endpoint,
            resource=self.stac_api,
            refresh_file=os.path.expanduser(token_storage_file),
        )

    @property
    def request_kwargs(self):
        return {
            "headers": self.headers,
            "auth": self.auth,
            "verify": self.egi_conf.verify,
            "timeout": self.egi_conf.timeout,
        }

    def handle_request(self, func: callable, action: str, **kwargs) -> bool:
        """
        Handle all request functions
        
        Uses standard request args, an action and some kwargs. Error handling then applies to all requests"""

        kwargs.update(self.request_kwargs)

        try:
            response = func(**kwargs)
            response.raise_for_status()

            match response.status_code:
                case 201:
                    self.publog.info(f"{action} Success")
                    return True

                case 202:
                    self.publog.info(f"{action} Queued")
                    return True

        except requests.exceptions.HTTPError as err:
            self.publog.error(
                f"{action} Failed: Error code {err.response.status_code} - "
                f"{err.response.content}")
            return False
        return True

    def login(self):
        """
        Perform basic token auth login
        """
        pass

    def publish(self, 
                collection: str,
                entry: dict[str, Any],
                ) -> None:
        """Publish an item to the EGI authenticated STAC endpoint.

        Args:
            entry (dict[str, Any]): entry to be published
        """

        self.publog.info(f'Posting to {self.stac_api}/collections/{collection}')
        return self.handle_request(
            requests.post,
            action='Publish',
            url=f"{self.stac_api}/collections/{collection}/items",
            json=entry,
        )

    def unpublish(self, collection: str, item_id: str):
        """
        Unpublish a record"""
        pass

    def patch(self, collection: str, item_id: str, entry: dict | list):
        """Publish an update to the EGI authenticated STAC endpoint.

        Args:
            entry (dict[str, Any]): entry to be published
        """

        self.publog.info(f'Patching to {self.stac_api}/collections/{collection}/items/{item_id}')
        return self.handle_request(
            requests.patch,
            action='Patch',
            url=f"{self.stac_api}/collections/{collection}/items/{item_id}",
            json=entry
        )