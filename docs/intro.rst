Publisher Introduction
======================

The **esg-publisher** or ``esgcet`` Python package contains a collection of command-line utilities to scan, manipulate and push dataset metadata to an *ESGF index node*.  The basic publication process includes several basic steps and sometimes `optional` steps. Publisher functionality is available via several submodles/classes in the package. 


The publisher software has undergone a significant change starting with v6.* of the software.  Prior versions involved storage of dataset metadata in the legacy ESGF data node PostgreSQL database and generation of `THREDDS` catalogs.   The actual publication to the ESGF index occured via catalog harvesting.  

The version 6 publisher is now integrated with the ESGF vocabulary management package ``esgvoc``, significantly simplifying the configuration within this package so that minimal project-specific hardcoded links are required. 

Publishing to ESGF-NG now requires synchronisation and adherence to a set of Controlled Vocabularies that can then be managed by ``esgvoc``. The publication process assumes the following prerequisitues:
#. The CVs for the project being published to are up to date and will work with your data (check relevant project-specific QC plugin tools)
#. A mapfile has been generated using ``esgprep`` (which is also integrated with ``esgvoc`` already at the latest version)
#. The data is already exposed for remote access (archived/stored at an existing data node.)

Publishing to ESGF-NG is now done simply by running the ``esgpublish`` command with the relevant inputs which will directly create a STAC record in the ESGF STAC index to represent your data.
* PIDs at the item-level are automatically generated in version 6 for downstream registering
* For supported projects, a ``cite-as`` link will be added later by the CMIP7 citation service (only applies to ``CMIP7``, ``CORDEX-CMIP6`` and ``CMIP6Plus`` as of December 2026)

For those familiar with the previous publisher, please be aware of the following distinctions between earlier versions and v6.* 

* A Python3.12 or higher environment is required.
* The configuration (.yaml) file format has some subtle changes from version 5, mostly where redundant information has been removed.

What esg-publisher DOES NOT do
******************************

*Please note* that the ESGF publisher software in this module *does not* upload data to ESGF.
It is meant to register dataset metadata of data hosted at a site that runs an ESGF *data node*.
See the `ESGF site <https://esgf.github.io>`_ for more information on data nodes.
Nor does the Python module manage a workflow of multiple datasets.  Employ other tools or techniques to manage such worklows.

Prerequisites
*************

* A python environment, eg. create one using ``venv``, ``conda`` (no longer free) or miniforge/``mamba``.
* Mountpoint to located data on the same host OR a remote url to the data for use with the ``xnetcdf`` package for remote NetCDF/zarr reading (NOTE: This is not currently supported in ``esgprep`` which will need to be upgraded separately to handle remote files.)
* Basic dataset information provided via the esg mapfile format (.map).   The most popular approach is using the `esgf-prepare/esgmapfile <https://esgf.github.io/esgf-prepare/>`_ utility. (Note the above restrictions as of December 2026 with remote files.)
* Familiarity with your project's requirements and ensure your data has been formatted to the project's specifications.  For instance, if you are participating in CMIP, you have read all the relevant information provided on the `CMIP website <https://wcrp_cmip.org/>`_

