import pytest

from esgcet.esgf15.process_kerchunk import (
    get_mapping,
    _extract_local_file_paths,
)



def test_get_mapping():

    data_node="esgf-node.ornl.gov"
    data_roots={
        "/nl/themis/esgf/cli137/world-shared/globus/user_pub_work": 
        "user_pub_work"
    }
    mapping = get_mapping(data_node, data_roots)
    assert mapping == (
        'https://esgf-node.ornl.gov/thredds/fileServer', 
        '/nl/themis/esgf/cli137/world-shared/globus'
    )

def test_extract_file_path():

    data_node="esgf-node.ornl.gov"
    data_roots={
        "/nl/themis/esgf/cli137/world-shared/globus/user_pub_work": 
        "user_pub_work"
    }
    mapping = get_mapping(data_node, data_roots)

    dataset_doc = [
        {
            "id":"CMIP6.PAMIP.NCAR.CESM2.pdSST-futArcSIC.r114i1p1f1.day.pr.gn.v20210715|esgf-node.ornl.gov",
            "type": "Dataset",
            "access": ["HTTPServer"],
        },
        {
            "id": "fake",
            "type": "File",
            "url": [
                "https://esgf-node.ornl.gov/thredds/fileServer/css03_data/CMIP6/PAMIP/NCAR/CESM2/pdSST-futArcSIC/r114i1p1f1/day/pr/gn/v20210715/"
                "pr_day_CESM2_pdSST-futArcSIC_r114i1p1f1_gn_20000401-20010601.nc|application/netcdf|HTTPServer",
            ],
        },
    ]

    files = _extract_local_file_paths(dataset_doc, mapping)

    assert files == [
        '/nl/themis/esgf/cli137/world-shared/globus/css03_data/CMIP6/PAMIP/NCAR/CESM2/'
        'pdSST-futArcSIC/r114i1p1f1/day/pr/gn/v20210715/'
        'pr_day_CESM2_pdSST-futArcSIC_r114i1p1f1_gn_20000401-20010601.nc' 
    ]
    print(files)
