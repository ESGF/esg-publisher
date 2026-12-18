# Vocabularies integration via esgvoc
from .assembler import ESGSTACAssembler as ESGSTACAssembler
from .item import ESGSTACItem as ESGSTACItem
from .stac_client import GlobusTransactionClient as GlobusTransactionClient
from .stac_client import EGITransactionClient as EGITransactionClient

def getTransactionClient(stac_config):
    sc = stac_config.get("stac_client", {})

    if "globus" in sc.get("redirect_uri", ""):
        return GlobusTransactionClient

    return EGITransactionClient