The esgcet package for ESGF Publication - |version|
================================================================


.. note:: 
     This site refers to the pre-release of the new ESGF version 6 publisher (ESGF-NG integration). See the official documentation for the current `main version<https://esg-publisher.readthedocs.io/en/stable/>`_

Esgcet is a package of publisher commands for publishing to the `ESGF
<https://esgf-node.ornl.gov/search>`_ search database.


TL;DR
-----

If you have conda or mamba on a Linux system you can install the publisher with the following into a fresh environment, and update to the latest version (|version|):::

     conda create -n esgf-pub  pip  # most commom
     conda activate esgf-pub
     pip install esgcet  
     esgpublish --version #  Ensure you have upgraded to the version above
     esgpublish # will print the usage information.


.. toctree::
   :maxdepth: 2

   intro
   whatsnew
   install
   autocurator
   cmor
   configuration
   esglogin
   esgpublish
   esgadd
   esgpidcitepub
   esgupdate
   esgunpublish
   notebooks
   troubleshooting
   contributing





