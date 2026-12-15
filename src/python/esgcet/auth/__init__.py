from .egi_client import EGITransactionClient as EGITransactionClient
from .globus_client import GlobusTransactionClient as GlobusTransactionClient

def getTransactionClient(stac_config):
    sc = stac_config.get("stac_client", {})

    if "globus" in sc.get("redirect_uri", ""):
        auth = "Globus"
    else:
        auth = "EGI"
    res = EGITransactionClient if auth == "EGI" else GlobusTransactionClient
    return res