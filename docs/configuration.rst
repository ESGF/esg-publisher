Configuration Files
===================

Almost all publisher commands require the use of a config file to list all configuration information. This includes the data/index node information, projects and more. 

See below for a full list of configuration parameters for version 6 of the publisher (now using ``esgvoc`` integrations).

    ## Data Node Configuration
    data_roots:
      /neodc/obs4MIPs: /data/esg_obs4mips # As with the old publisher, "/neodc/obs4MIPs/" is replaced by "/data/esg_obs4mips" in the remote url path.
    data_node: ceda.ac.uk # Will be set as the alternate:site name for all assets and is used with `https://esgf.` to generate the remote download path.
    mountpoints:
    
    ## Configure logging at this granularity or using flags for the publisher commands
    verbose: false
    silent: false

    ## Vocabulary Change requirements for publishing - on a per-dataset level, specific parameters may need to be changed/added
    overrides:
      processing_code_location: 'undefined' # Can specify overrides to the attribute extraction, especially if the publisher-extracted values display as invalid/error.
    exclusions:
    - license # To exclude a non-required property from the STAC record generated (use as needed if publisher-extracted values are invalid.)
    - file:tracking_id # To exclude invalid tracking IDs as these are not strictly required in the individual assets.
    supplementary_links:
      technote:
        rel: "technote"
        href: "https://esgf.ceda.ac.uk/example/file.pdf"
        type: "application/pdf"
        title: "Dataset Tech Note"

    ## Project Specs
    project: obs4mips # Specify the esgvoc collection name (typically lowercase)
    collection: obs4MIPs # Specify the STAC collection name (typically mixed-case)
    access: HTTPS # Access method - for non-https create an issue in this repo as only HTTPS is supported as of December 2026

    ## STAC Configuration
    stac_api: https://search-int.east.esgf.io # STAC API (east or west) for use inside the item links.
    stac_config:
      stac_transaction_api: # Transaction API where requests are sent.
        base_url: https://transaction-int.east.esgf.io
        scope_endpoint: https://transaction-int.east.esgf.io/scope
        timeout: 60
    token_storage_file: 'local/token.json'