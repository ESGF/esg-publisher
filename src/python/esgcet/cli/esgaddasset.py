import argparse
import json
import os
import sys
from pathlib import Path

import esgcet.util.logger as logger
from esgcet.util.args import load_config
from esgcet.auth import getTransactionClient
from esgcet.stac import ESGSTACItem

log = logger.ESGPubLogger()
publog = log.return_logger("esgstacpub")


def get_args():
    parser = argparse.ArgumentParser(
        description="Add assets to existing data sets via ESGF STAC Transaction API."
    )

    home = str(Path.home())
    def_config = home + "/.esg/esg.yaml"
    parser.add_argument(
        "--globus-collection-uuid",
        dest="rep_globus",
        help="UUID of Globus collection to access replicated item",
    )
    parser.add_argument(
        "--datanode",
        dest="rep_datanode",
        help="Datanode that will be used to identify replicated assets of the item",
    )
    parser.add_argument(
        "--agg-url",
        dest="rep_path",
        help="Url of reference file or other aggregated asset to add",
    )
    parser.add_argument(
        "--prefix",
        dest="rep_prefix",
        help="Url path prefix that proceeds the dataset DRS in the url",
    )
    parser.add_argument(
        "--config",
        "-cfg",
        dest="cfg",
        default=def_config,
        required=True,
        help="Path to yaml config file.",
    )
    parser.add_argument(
        "--silent", dest="silent", action="store_true", help="Enable silent mode."
    )
    parser.add_argument(
        "--verbose", dest="verbose", action="store_true", help="Enable verbose mode."
    )
    parser.add_argument(
        "--agg",
        help="Add an aggregtion of the specified type [zarr|kerchunk|virtualizarr|icechunk|CFA]. --rep-path is the url for the item",
        default=None,
    )
    parser.add_argument(
        "--dataset-id",
        help="ID of the dataset to add the asset (aggregate or files)",
        default=None,
    )
    parser.add_argument(
        "--pub-rec",
        dest="json_data",
        default=None,
        help="JSON file output from esgpidcitepub or esgmkpubrec.",
    )
    parser.add_argument(
        "--replica-hrefs",
        dest="replica_hrefs",
        default=None,
        help="YAML file describing hrefs of specific assets to replicate if needed.",
    )
    pub = parser.parse_args()

    return pub

def get_from_cfg_or_cli(
        cfg_val: str | bool | None,
        cli_val: str | bool | None) -> bool:
    """
    Allow cli or cfg to determine value.
    
    CLI override has priority."""

    val = cli_val
    if val is None and cfg_val:
        val = cfg_val
        if isinstance(val, str):
            val = (
                'true' in val or 
                'yes' in val)
    return val

def run():
    a = get_args()

    if not os.path.exists(a.cfg):
        publog.error("Config file not found. " + a.cfg + " does not exist.")
        return
    if os.path.isdir(a.cfg):
        publog.error(
            "Config file path is a directory. Please use a complete file path."
        )
        return

    config = load_config(a.cfg)

    if a.replica_hrefs:
        replica_hrefs = load_config(a.replica_hrefs)

    if not a.dataset_id:
        publog.error(
            "Dataset ID not specified - adding STAC Asset requires existing Item"
        )
        return

    silent  = get_from_cfg_or_cli(config.get('silent'), a.silent)
    verbose = get_from_cfg_or_cli(config.get('verbose'), a.verbose)

    config["verbose"] = verbose
    config["silent"] = silent

    rc = True

    # Rep Datanode from CLI or config
    if a.rep_datanode:
        site = a.rep_datanode
    else:
        site = config["data_node"]

    # Location prefix or agg_url
    if (not a.rep_prefix) and (not a.agg) and (not a.replica_hrefs):
        publog.info(
            "Neither replica information nor aggregation type set.  Nothing to do, exiting..."
        )
        return

    collection = config.get('collection') # Or CLI

    # Get STAC API from config only
    stac_conf = config.get("stac_config", {})
    stac_api  = stac_conf.get("stac_api", "")
    if not stac_api:
        publog.exception("STAC API not set - cannot perform updates")
        return

    # Check whether this needs improving
    stac_item = ESGSTACItem(item_id=a.dataset_id, collection=collection, 
                            stac_api=stac_api, verbose=verbose, silent=silent)

    if not stac_item.exists:
        publog.error(
            f"Item {a.dataset_id} not found in collection {collection}"
            " - Exiting...")
        return

    stac_ops = []
    client = getTransactionClient(config["stac_config"])
    tc = client(config['stac_config'])

    # Adding asset by PATCH operation - may require multiple operations in one go.
    if a.agg:
        agg_op = stac_item.add_aggregate(a.agg, a.rep_path, site)
        stac_ops += agg_op
    elif a.json_data:
        with open(a.json_data) as f:
            new_json_data = json.load(f)
        asset_op = stac_item.add_asset(new_json_data, site)
        stac_ops += asset_op
    elif a.rep_prefix or a.rep_datanode:
        replica_op = stac_item.add_replica(a.rep_datanode, template='https://{}/{}', 
                                           prefix=a.rep_prefix, specify_replicas=replica_hrefs)
        stac_ops += replica_op

        # Adding a replica
        # if a.rep_prefix:
        #     if "https_url" in config:
        #         http_template = config["https_url"].split("|")[0]
        #     else:
        #         http_template = (
        #             f"https://{site}/thredds/fileServer/{a.rep_prefix}" + "/{}/{}"
        #         )
        #     if a.rep_globus:
        #         rep_globus = a.rep_globus
        #     else:
        #         rep_globus = config.get("globus_uuid", "")
        #     rep_op = stac_item.add_replica(site, http_template, a.rep_prefix, rep_globus)
        #     stac_ops += rep_op

    publog.debug(stac_ops)
    rc = tc.patch(collection, item_id=a.dataset_id, entry=stac_ops)
    publog.debug(f"Returned {rc}")
    return rc


def main():
    rc = run()
    if not rc:
        exit(1)

    exit(0)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
    main()
