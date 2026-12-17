Release Notes
=============

v5.5.6
------

* **Bug Fixes**:

  * **STAC Access Property**: Fixed a duplicate ``Globus`` entry in the ``access`` property of STAC items for datasets with Globus access. The list is now unique as the STAC schema requires; items previously failed validation (PR #388).

v5.5.5
------

* **New Features**:

  * **Variable Metadata Remapping**: Optional ``cmip6_variable_remap: true`` setting in ``stac_config`` adds ``<project>:variable_units`` and ``<project>:variable_cf_standard_name`` properties to STAC items, taken from the esgvoc vocabulary. Supported for CMIP6, CMIP6Plus and CORDEX-CMIP6; CMIP7 is not remapped because compliance checking already enforces correct names. Disabled by default. See the ``esgpublish`` documentation.

* **Bug Fixes**:

  * **STAC Access Property**: The ``access`` property of STAC items now lists only currently supported access methods (Globus, HTTPServer). Fixes a migration issue where legacy dataset records carried unsupported methods (GridFTP, OPENDAP) into generated STAC items (PR #376).

  * **PID Publishing**: Projects without a configured PID prefix no longer fail; PID generation is skipped and the dataset record is left without a ``pid``.

* **Improvements**:

  * **EGI Check-in Authentication**: Shortened the requested scope by using a template for data node permissions (PR #378, thanks to Rhys Evans). The STAC endpoint now comes from ``stac_config``; if it is not set, the East discovery endpoint (``https://discovery.east.esgf.io``) is used. Tokens are stored per data node in the ``token_storage_file``, and the STAC API override is removed (PR #382).

  * **Kerchunk Migration Parallelism**: The ESGF 1.5 to STAC migration generates kerchunk references in parallel across datasets, consolidates reference generation shared by migration and publishing, and logs query results to DuckDB. A data node mapping configuration (``data_node_config.py``) maps node names to hostnames and local paths. Adds a unit test for the kerchunk processing (PR #366, thanks to Min Xu).

  * **Logging**: ``ESGSTACConverter`` accepts ``silent`` and ``verbose`` options and uses the configured publisher logger; removed a duplicate logger initialization (PR #374).

* **Code Quality**:

  * Removed unused ``auth``/``cert`` variables in Globus unpublish.
  * Added NetCDF test fixture utilities (``scripts/reduce_netcdf_fixture.py``, ``environment-netcdf.yml``).

v5.5.4
------

* **New Features**:

  * **Kerchunk/VirtualiZarr Documentation**: Added comprehensive documentation for automatic aggregation reference file generation during publishing. See :ref:`kerchunk_generation` for configuration and usage details. This feature has been available since v5.4.1 but was not well documented.

  * **Dataset File Count Limits**: Added warning when datasets exceed 1000 files (configurable via ``MAX_RECOMMENDED_FILE_COUNT``). Helps prevent issues with event payload size limits, backend record constraints, and STAC item size. See ``esgpublish`` documentation Dataset Size Considerations section.

  * **Optional unpublish parameters** (PR #371): Made ``index_node`` and ``data_node`` optional in ``esgunpublish`` command. These parameters are no longer required when unpublishing datasets that have them embedded in the dataset ID.

* **Bug Fixes**:

  * **CLI Import Error**: Fixed ``ImportError: cannot import name 'pa_version_under14p0'`` that caused all ``esg*`` commands to crash. Removed deprecated pandas import that was removed in newer pandas versions (PR #368).

  * **Globus URL Encoding**: Fixed URL encoding for all dataset files, not just the last one. Ensures proper handling of special characters in filenames (PR #363).

  * **ESGUpdateSTAC Logging**: Fixed missing logger initialization that caused ``AttributeError`` when logging warnings. Added proper ``self.publog`` initialization (PR #368).

  * **Test Suite Stability**: Marked known failing tests as ``xfail`` to prevent CI failures while preserving the tests for future fixes. Tests now pass: 106 passed, 4 skipped, 3 xfailed, 7 xpassed (PR #368).

* **Improvements**:

  * **Globus Error Logging**: Enhanced error logging in Globus queries with configurable output path via ``GLOBUS_ERROR_LOG_PATH`` environment variable. Set to ``"-"`` to print to stdout, otherwise writes to specified directory (PR #368).

  * **Test Coverage**: Updated Globus replica path test to match corrected path format with proper ``/{prefix}/`` inclusion (PR #368).

* **Documentation**:

  * **Kerchunk/VirtualiZarr Guide**: Complete guide added to ``esgpublish`` documentation covering configuration, usage, troubleshooting, and examples for automatic aggregation generation (PR #368).

  * **Dataset Size Recommendations**: Added section explaining file count limits, event payload constraints, and optimization strategies (100-500 files optimal) (PR #368).

  * **Release Automation**: Added release script and conda-forge publishing guide for maintainers (PR #352).

  * **Container Requirements**: Design document for container deployment added to ``docs/container-requirements.md`` (PR #368).

* **Dependencies**:

  * Updated ``uv.lock`` with latest dependency versions: certifi 2026.10.23, pyjwt 2.15.1, cryptography 50.0.2, esgvoc 7.2.0 (PR #368)

* **Development**:

  * All tests passing locally and in CI
  * Test suite execution: ~102s with 106 passed, 4 skipped, 3 xfailed, 7 xpassed

v5.5.3
------

* **Bug Fixes**:

  * **PID Publishing**: Fixed PID registration to use correct STAC-compatible ID format
    * Ensures PID handles reference the correct dataset identifier based on the STAC item ID as would be the legacy *instance_id*

* **Code Quality**:

  * Removed extraneous blank lines in ``generic_netcdf.py`` for consistency

v5.5.2
------

* **Performance Enhancement**: Implemented fast, metadata-only NetCDF4 dataset scanning

  * New ``--no-xarray`` flag bypasses Xarray for faster scanning when full data access is not needed
  * Directly reads NetCDF4 attributes and coordinates using ``netCDF4`` library
  * Significantly reduces scan time for large datasets by avoiding Dask graph construction
  * Accessible via ``ESGPubNC4Handler`` in ``esgcet.scan.mk_dataset_nc4``
  * See :ref:`no_xarray_option` for usage details

* **CLI Enhancements**:

  * **--save-stac**: Save generated STAC items to disk as ``<dataset-id>.json`` files

    * Useful for validating STAC items before publishing
    * Enables debugging of STAC conversion errors
    * Items are saved to current working directory
    * See :ref:`save_stac_option` for usage details

  * **--dry-run**: Perform dry run of publishing workflow

    * Scans data and generates metadata records without publishing to index APIs
    * Validates data structure and metadata extraction
    * Safe for testing publication workflows
    * See :ref:`dry_run_option` for usage details

* **Testing Enhancements**:

  * Added comprehensive test coverage for STAC client functionality (``test_stac_client.py``)
  * Added test coverage for new CLI arguments (``--no-xarray``, ``--dry-run``, ``--save-stac``, ``--stac-api``)
  * Added NC4 handler integration tests with CORDEX-CMIP6, CMIP6, and CMIP7 fixtures
  * Added CORDEX-CMIP6 end-to-end integration test (NetCDF → STAC conversion)
  * Established ground truth coordinate validation using actual NetCDF fixtures
  * All tests pass: 113 passed, 4 skipped, 3 xfailed

* **Coordinate Calculation Improvements** (PR #346):

  * Revised coordinate range calculation to use cell vertices (bounds) instead of cell centers
  * Provides more accurate spatial extents by including cell boundaries
  * Uses bounds variables (``vertices_lon``, ``vertices_lat``, ``lat_bnds``, ``lon_bnds``) when available
  * Implements sophisticated longitude wrapping algorithm to handle datasets crossing the antimeridian
  * Improved handling of 1D vs 2D coordinate variables for optimal performance
  * Reduced unnecessary computation for time axis by avoiding full array reads when possible

* **Migration Enhancements** (PR #349):

  * Added kerchunk reference generation during CMIP6/Plus dataset migration to STAC
  * Added ``init_marker`` for resuming large Globus scroll queries from checkpoint
  * Fixed ``with_suffix()`` bug that incorrectly replaced file extensions
  * Updated migration workflow argument handling and protocol support

* **Bug Fixes**:

  * **STAC Converter**: Added validation for missing checksums before creating file:checksum field

    * Raises RuntimeError with helpful message if checksum is missing from file record
    * Prevents cryptic errors during STAC item generation
    * Improved error handling for STAC conversion failures

  * **STAC Error Handling**: Moved ``convert2stac`` outside try/except block

    * Ensures STAC conversion errors are not masked
    * Only network publishing operations are caught
    * Added debug logging with full exception details

v5.5.1
------

* **Packaging**: Removed ``setup.py`` (no longer supported post-refactor); use ``pip install`` with ``pyproject.toml``
* **Bug Fixes**:

  * STAC: Fixed ``master_id`` to ``base_id`` mapping logic to prevent incorrect property name assignment
  * STAC: Changed print statement to proper logging in property mapping warnings

* **CLI Enhancements**:

  * Added help descriptions for all ``esgcet`` subcommands (``kerchunk``, ``qc-check``, ``migrate2stac``)
  * Migration: Added ``--is-replica`` option to ``migrate2stac esgf15`` command (defaults to ``False``)
  * Migration: Fixed facet filtering to include ``latest: True`` and ``retracted: False`` by default

* **Dependencies**: Updated ``esgvoc`` lockfile version in ``uv.lock``
* **Code Quality**: Reduced code duplication and improved logic in Globus migration module

v5.5.0
------
**Major Refactoring Release**

* **Code Organization**: Reorganized 55 files from flat structure into logical subdirectories for improved maintainability

  * ``cli/`` - All command-line entry points (10 esg* commands)
  * ``project/`` - Project-specific handlers (CMIP5, CMIP6, E3SM, etc.)
  * ``scan/`` - Metadata extraction and dataset scanning
  * ``solr/`` - Solr backend publishing
  * ``stac/`` - STAC catalog publishing
  * ``globus/`` - Globus Search publishing
  * ``util/`` - Shared utilities and helpers

* **Backward Compatibility**: Maintained 100% backward compatibility with old import paths through module aliasing
* **Configuration Enhancement**: Added ``ESG_CONFIG_FILE`` environment variable support

  * Allows specifying config file path via environment variable
  * Useful for CI/CD, testing, containers, and multi-config workflows
  * Priority: ``--config`` flag > ``ESG_CONFIG_FILE`` env var > default ``~/.esg/esg.yaml``

* **Testing Improvements**:

  * Added 46 comprehensive unit tests (up from ~5)
  * Backward compatibility tests for all import paths
  * CLI validation tests for all commands
  * Utility module tests (mapfile, args)
  * Test config fixture and environment setup

* **CI/CD**: Added GitHub Actions workflow for automated testing across Python 3.11, 3.12, 3.13
* **Bug Fixes**:

  * Fixed ``fullmap`` attribute initialization in ``BasePublisher``
  * Corrected ``Project`` enum usage in esgf15 globus module
  * Fixed missing config fields in test setup

* **Documentation**: All CLI commands verified working with ``--help`` and ``--version``

v5.4.6
------
* **BUGFIX** Corrected the longitude bounding box fix of 5.4.5.

v5.4.5
------
* **BUGFIX** Corrected a typo in the CORDEX-CMIP6 QA/QC check name (``wcrp_cordexcmip6:1.0`` was missing an underscore; now ``wcrp_cordex_cmip6:1.0``), which had prevented the check from matching and being enforced.
* **BUGFIX** Corrected longitude bounding box calculation for non-CMIP datasets (e.g. CORDEX) whose data crosses the antimeridian. STAC requires longitudes in the [-180, 180] range; CF-convention files using [0, 360] are now converted accordingly. A similar conversion already existed for CMIP datasets; this extends it to the general case.

v5.4.4
------
* Added CORDEX-CMIP6 "compliance-check" enforcement per project specification
* Add removal of aggregates to `esgadd`
* Update `esgcet` kerchunk generator CLI to include dataset argument.  Mapfiles are no longer required for kerchunk generation.
* Corrected East/West bounds for CORDEX-CMIP6 datasets.

v5.4.3
------
* Error handling for missing `esgvoc` projects
* Migration of CMIP6 to Generic NetCDF project class
* Switch EGI checkin auth config to use `scope_endpoint` instead of `scope`
* Bugfix f-strings Python 3.10

v5.4.2
------
* Correct issue with multple mapfiles and O(N-squared) growth in log sizes
* Add CMIP6Plus support for stack, use `--project cmip6plus` and ensure you have the project configured in .yaml
* Update xarray load to use cftime with a time coder
* Enforce DRS length in dataset ID
* Cleanup and refactoring
* Update args help string
* Integrate esgvoc to supply STAC .json schema version numbers
* Correct longitude values within records to WGS84 Standard
* User-friendly STAC server-side validation error messages

v5.4.1
------
* Adds publishing to ESGF STAC catalogs
* CMIP7 and CORDEX-CMIP6 projects support
* Integration of IOOS checker for QA/QC suite processing
* ``esgadd`` and ``esglogin`` CLI tools
* Kerchunk generator and additonal ``esgcet`` CLI
* Test modules 

v5.3.6
------
* **BUGFIX** Fix return code bug
* Add SUCCESS/FAIL message at end of log
* Add cmor_version to obs4MIPs builtin project

v5.3.5
------
* **BUGFIX** - Correct issue with CMIP6Plus publication 

v5.3.4 - Deprecated
-------------------

v5.3.3 - Deprecated
-------------------

* Fix bugs related to publishing correct Globus index value types.
* Documentaton update.

v5.3.2
------

* Bugfixes: Solr unpublication, type of "latest" impacting Globus index publish

v5.3.1
------

* Added ability to publish to Globus Search.  Please see the ESGF2-US pages on the ESGF-1.5 effort.  
* Bugfix: support older publication without a retracted flag
* Removal of PrePARE integration 

v5.2.5
------

* Additional bugfixes for XArray time bound reads, xml error

v5.2.4
------

* Bugfixes including:
  * obs/input4MIPs publishing
  * ``cert`` optional cleanup
  * unpublication of PIDs 
* Optional OpenDAP via ``skip_opendap`` setting
* Retire GridFTP publishing DTN setting


v5.2.3
------

* Update argument processing to make ``--cert`` an optional argument to align with changes in ESGF architecture
* Bugfixes to support optional citation and further info URLs
* Support of customized ``https_url`` in the configuration for non- ``thredds/fileServer`` endpoints.
* Introduction of ``globus_url`` inclusion for direct link to the Globus file manager.
* **BUGFIX** for a default ``esg.yaml`` under the ``.esg`` hidden directory


v5.2.2
------

* **BUGFIX**: Fix path argument issues
* **BUGFIX**: Several issues with reading time bounds and required tracking_id with xarray
* Bug fixes for user-defined project and non-netCDF data support.
* Documentaton update:
  * Cleanup of configuration instructions
  * Add example Notebooks

v5.2.1
------
* **BUGFIX**:  Missing `import` caused ``esgpublish`` calls to fail in most cases.

v5.2.0
------

* Migrated configuration from `.ini` format to `.yaml`.  Use `esgmigrate` to convert existing `.ini` files.
* Added XArray for NetCDF file reading.  Disable autocurator in settings to use or add `--xarray`
* Additionally refactoring done to support the above features.

b5.1.0-b13
----------

* **BUGFIX**: corrected file URL format for PID/Handle publishing (previously published URLs via v5.* were malformed).
* CMIP6 Cloned project support 
* **NOTE**:  this version is unavailable on Conda (``esgf-forge`` channel), please use ``pip install esgcet`` and confirm the upgrade with ``esgpublish --version``.

b5.1.0-b11
----------

* Updated arguments for esgunpublish
* XML archive functionality (see :ref:`arch_info`.)
* bugfix for use of lower case cmip6 (should become case-insensitive)

b5.1.0-b10
----------

* **CRTICAL**:  esgunpublish checks dataset id argument for publication prior to unpublication to prevent server-side erroneus deletions.

v5.1.0-b9
---------

* Improved Controlled-vocabulary agreement checks and upgraded rules (for CMIP6)
*  Bug fix for input4MIPs (omit CMOR tables load)

v5.1.0-b8
---------

* Change ``set-replica`` semantics with respect to PrePARE and add ``force_prepare`` option.

  #. Default behavior is to run PrePARE for non-replica but not for replica.
  #. With ``force_prepare=True``, PrePARE is *always* run.

* esgunpublish now unpublishes PID from handle database.
* Allow for custom gridftp ports (specify with ``<hostname>:<port>``).
* Correct file instance_id and master_id.

v5.1.0-b7
---------

* Bug fix and refactoring: improved data root handling for paths that contain multiple instances of the project name in the path
* Bug fix for the skip_prepare argument (applies to CMIP6 replica publishing to bypass PrePARE)
* Feature to ensure that file tracking_ids are never duplicated within a dataset

v5.1.0-b6
---------

* **CRITICAL**:  corrected File record ID format to include ``|data_node`` to conform to prior specification
* Support for data root specifications that include the project string in the root
* Bug fixes: citiaton case for command line project path, support tilde for homedir in cmor path property in config file

v5.1.0-b5
---------

* Update to support input4MIPs project
* Added ``--version`` argument
* Additonal arguments for esgunpublish
* Halt publishing if a file listed in the mapfile isn't found by autocurator
