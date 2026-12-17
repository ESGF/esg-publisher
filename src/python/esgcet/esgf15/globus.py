
from enum import Enum
import json

from globus_sdk import (
    SearchClient,
    SearchScrollQuery,
    SearchQueryV1,

)
from typing import Any, Literal, Generator

from collections import defaultdict

from esgcet.util import logger
from pandas.core.dtypes.inference import is_re


log = logger.ESGPubLogger()
publog = log.return_logger(__name__)

class Project(str, Enum):

    """read-only projects."""
    CMIP3 = "CMIP3"
    CMIP5 = "CMIP5"
    CMIP6 = "CMIP6"
    CREATETP = "CREATE-IP"
    E3SMSUPPL = "e3sm-supplement"
    GEOMIP = "GeoMIP"
    LUCID = "LUCID"
    TAMIP = "TAMIP"
    GFDL_CMIP6 = "GFDL-CMIP6"
    GFDL_CMIP5 = "GFDL-CMIP5"
    GFDL_LLNL_CMIP6 = "GFDL-LLNL-CMIP6"
    GFDL_LLNL_CMIP5 = "GFDL-LLNL-CMIP5"

    """read-write projects."""
    CMIP6PLUS = "CMIP6Plus"
    DRCDP = "DRCDP"
    E3SM = "e3sm"
    INPUT4MIPS = "input4MIPs"
    OBS4MIPS = "obs4MIPs"
    WRPMIP = "WrPMIP"



class ESGFGlobusIndex:

    ESGF_Globus_Index = {
        "ESGF2-US-1.5-Catalog": "a8ef4320-9e5a-4793-837b-c45161ca1845"
    }

    """ class for ESGF Globus Index """

    def __init__(
        self,*,
        globus_index_name:str = "ESGF2-US-1.5-Catalog",
        init_marker: str | int | None = None,

    ) -> None:

        if globus_index_name in self.ESGF_Globus_Index:
            self.index_id = self.ESGF_Globus_Index[globus_index_name]
        else:
            raise ValueError("the index is not supported")

        self.query_client = SearchClient()
        self.marker: str | int | None = init_marker
        self.next_marker:str | int | None = None

    @staticmethod
    def _generate_query_dict(
        meta_type: Literal['File', 'Dataset'],
        project: Project,
        fixed_facet: dict[str, Any],
        data_node: str,
        is_replica: bool | None= False,
    ) -> dict[str, Any]:

        query_dict= {"filters":[]}
        for key, val in fixed_facet.items():
            query_dict["filters"].append({
                "field_name": key,
                "values": val if isinstance(val, list) else [val],
                "type": "match_all",
            })

        query_dict["filters"].append(
            {
                "field_name": 'data_node',
                "values": [data_node],
                "type": "match_all",
            }
        )

        query_dict["filters"].append(
            {
                "field_name": 'project',
                "values": [project.value],
                "type": "match_all",
            }
        )

        query_dict["filters"].append(
            {
                "field_name": 'type',
                "values": [meta_type],
                "type": "match_all",
            }
        )

        if is_replica is not None:
            query_dict["filters"].append(
                {
                    "field_name": "replica",
                    "values": [is_replica],
                    "type": "match_all",
                }
            )


        return query_dict


    def query_dataset_file(
        self,
        project: Project,
        fixed_facet: dict[str, Any],
        data_node: str,
        dataset_file: str | None = None,
        is_replica: bool | None = False,
        dataset_limit: int = 1000,
    ) -> Generator[list[list[dict[str, Any]]], None, None]:
        """query index using project and a fixed_facet"""

        query_dict_dset = self._generate_query_dict(
            'Dataset',
            project,
            fixed_facet,
            data_node,
            is_replica,
        )
        if dataset_file is None:
            query_str = SearchScrollQuery(limit=dataset_limit, additional_fields=query_dict_dset)

            if self.marker is not None:
                query_str["marker"] = self.marker

            paginator = self.query_client.paginated.scroll(self.index_id, query_str)

        else:
            if self.marker is not None and isinstance(self.marker, int):
                dataset_offset = self.marker
            else:
                dataset_offset = 0

            paginator = self._dataset_file_globus_paginator(
                 dataset_file,
                 query_dict_dset,
                 dataset_limit,  # consistent with the above code
                 dataset_offset,
            )

        #from the decision, that if the dataset latest=True, we do not check the
        #latest for files assoicated with the dataset. Reason: somehow, some ncar
        #file records shows latest=False, but their dataset latest=True
        file_fixed_facet = fixed_facet.copy()
        file_fixed_facet.pop("latest", None)

        query_dict_file = self._generate_query_dict(
            'File',
            project,
            file_fixed_facet,
            data_node,
            is_replica,
        )

        query_dict_file["sort"] = [
            {
                "field_name": "id",
                "order": "asc"
            }
        ]

        for response in paginator:
            if self.next_marker is not None:
                self.marker = self.next_marker

            if response.data['total'] == 0:
                #raise ValueError(
                publog.error(
                    "Cannot find any dataset using the query filter:\n"
                    f"{json.dumps(query_dict_dset)}"
                )
                continue
            # the paginator will go to one more page, in some cases
            # continue is enough as it will trigger the stopiteration
            if response.data.get('marker') is None:
                continue

            if dataset_file is None:
                self.next_marker = response.data.get('marker')
            else:
                self.next_marker = self.marker + dataset_limit

            result_dict = defaultdict(list)
            dataset_ids = []
            for g in response.data["gmeta"]:
                dataset_ids.append(g["subject"])
                result_dict[g["subject"]] = [g["entries"][0]["content"]]


            filters = [
                *query_dict_file["filters"],
                {
                    "field_name": "dataset_id",
                    "values": dataset_ids,
                    "type": "match_any",
                },
            ]

            search_result = self.query_client.post_search(
                self.index_id,
                SearchQueryV1(
                    limit=10000,
                    offset =0,
                    filters=filters,
                    sort=query_dict_file["sort"]
                )
            )

            if search_result["total"] > 10000:
                raise ValueError("Over Globus post search limit, reduce the limit_dataset")

            for gmeta in search_result["gmeta"]:
                ds_id = gmeta["entries"][0]["content"]["dataset_id"]
                result_dict[ds_id].append(gmeta["entries"][0]["content"])

            yield list(result_dict.values())



#-    def retrieve_dataset_file_batches(
#-        self,
#-        dataset_response: Any,
#-        query_dict_file: Mapping[str, Any],
#-        *,
#-        max_files: int = 50_000,
#-        scroll_page_size: int = 1_000,
#-        fetch_size: int = 1_000,
#-        db_path: str | Path = "globus_files.duckdb",
#-    ) -> Iterator[DatasetBatch]:
#-
#-        """
#-        Retrieve file records using Globus Scroll API, stage them in
#-        DuckDB, and yield dataset groups in file-count-limited batches.
#-
#-        Each dataset remains intact and is never split across batches.
#-
#-        Args:
#-            dataset_response:
#-                Response from the initial dataset POST search.
#-
#-            query_dict_file:
#-                Existing file search query configuration.
#-                Its filters are retained, but its sort is not used
#-                because Globus Scroll does not support sorting.
#-
#-            max_files:
#-                Maximum total number of file records per output batch.
#-
#-            scroll_page_size:
#-                Number of file records requested per Globus scroll page.
#-
#-            fetch_size:
#-                Number of DuckDB rows fetched at a time.
#-
#-            db_path:
#-                Disk-backed DuckDB database path.
#-
#-        Yields:
#-            A list of dataset groups. Each group contains the dataset
#-            metadata followed by its associated file metadata.
#-        """
#-
#-        if max_files <= 0:
#-            raise ValueError("max_files must be greater than zero.")
#-
#-        if scroll_page_size <= 0 or fetch_size <= 0:
#-            raise ValueError("Page sizes must be greater than zero.")
#-
#-        # --------------------------------------------------
#-        # 1. Keep dataset records in Python memory
#-        # --------------------------------------------------
#-
#-        result_dict: defaultdict[str, list[dict[str, Any]]]
#-        result_dict = defaultdict(list)
#-
#-        for gmeta in dataset_response.data["gmeta"]:
#-            ds_id = gmeta["subject"]
#-            result_dict[ds_id] = [
#-                gmeta["entries"][0]["content"]
#-            ]
#-
#-        dataset_ids = list(result_dict)
#-
#-        if not dataset_ids:
#-            return
#-
#-        # --------------------------------------------------
#-        # 2. Construct the file search filters
#-        # --------------------------------------------------
#-
#-        filters = [
#-            *query_dict_file["filters"],
#-            {
#-                "field_name": "dataset_id",
#-                "values": dataset_ids,
#-                "type": "match_any",
#-            },
#-        ]
#-
#-        # --------------------------------------------------
#-        # 3. Initialize DuckDB
#-        # --------------------------------------------------
#-
#-        db_path = Path(db_path)
#-        db_path.parent.mkdir(parents=True, exist_ok=True)
#-
#-        con = duckdb.connect(str(db_path))
#-
#-        try:
#-            # Start with a clean staging table.
#-            con.execute("DROP TABLE IF EXISTS files")
#-
#-            con.execute("""
#-                CREATE TABLE files (
#-                    dataset_id VARCHAR NOT NULL,
#-                    content JSON NOT NULL
#-                )
#-            """)
#-
#-            # --------------------------------------------------
#-            # 4. Retrieve all file records using Globus Scroll
#-            # --------------------------------------------------
#-
#-            scroll_query = SearchScrollQuery(
#-                limit=scroll_page_size,
#-                additional_fields={
#-                    "filters": filters,
#-                },
#-            )
#-
#-            marker: str | None = None
#-            total_files = 0
#-            page_number = 0
#-
#-            while True:
#-
#-                # First request has no marker.
#-                if marker is None:
#-                    response = self.query_client.scroll(
#-                        self.index_id,
#-                        scroll_query,
#-                    )
#-                else:
#-                    response = self.query_client.scroll(
#-                        self.index_id,
#-                        scroll_query,
#-                        marker=marker,
#-                    )
#-
#-                data = response.data
#-                gmeta_records = data["gmeta"]
#-
#-                # Extract the current scroll page.
#-                rows: list[tuple[str, str]] = []
#-
#-                for gmeta in gmeta_records:
#-
#-                    entries = gmeta.get("entries", [])
#-
#-                    if not entries:
#-                        continue
#-
#-                    content = entries[0]["content"]
#-                    ds_id = content["dataset_id"]
#-
#-                    rows.append((
#-                        ds_id,
#-                        json.dumps(content, ensure_ascii=False),
#-                    ))
#-
#-                # Append the current page to DuckDB.
#-                if rows:
#-                    con.executemany(
#-                        """
#-                        INSERT INTO files (dataset_id, content)
#-                        VALUES (?, ?::JSON)
#-                        """,
#-                        rows,
#-                    )
#-
#-                page_number += 1
#-                total_files += len(rows)
#-
#-                print(
#-                    f"Scroll page {page_number}: "
#-                    f"{len(rows)} files; "
#-                    f"{total_files} files retrieved."
#-                )
#-
#-                # Check whether another page exists.
#-                if not data.get("has_next_page", False):
#-                    break
#-
#-                marker = data.get("marker")
#-
#-                if not marker:
#-                    raise RuntimeError(
#-                        "Globus returned has_next_page=True "
#-                        "but did not provide a scroll marker."
#-                    )
#-
#-            print(
#-                f"Scroll completed. "
#-                f"Total files retrieved: {total_files}"
#-            )
#-
#-            # --------------------------------------------------
#-            # 5. Create an ordered DuckDB cursor
#-            # --------------------------------------------------
#-
#-            cursor = con.execute("""
#-                SELECT dataset_id, content
#-                FROM files
#-                ORDER BY dataset_id
#-            """)
#-
#-            rows_iter = iter_duckdb_rows(cursor, fetch_size)
#-            next_row = next(rows_iter, None)
#-
#-            # --------------------------------------------------
#-            # 6. Reconstruct datasets and generate batches
#-            # --------------------------------------------------
#-
#-            batch: DatasetBatch = []
#-            batch_file_count = 0
#-
#-            # Iterate over all original dataset IDs.
#-            # This also preserves datasets with zero files.
#-            for ds_id in sorted(result_dict):
#-
#-                dataset_files: list[dict[str, Any]] = []
#-
#-                # Consume all file records belonging to this dataset.
#-                while next_row is not None and next_row[0] == ds_id:
#-
#-                    _, content_json = next_row
#-
#-                    dataset_files.append(
#-                        json.loads(content_json)
#-                    )
#-
#-                    next_row = next(rows_iter, None)
#-
#-                # Detect unexpected file records.
#-                if next_row is not None and next_row[0] < ds_id:
#-                    raise RuntimeError(
#-                        f"Unexpected dataset ID in DuckDB: "
#-                        f"{next_row[0]}"
#-                    )
#-
#-                nfiles = len(dataset_files)
#-
#-                # Construct one complete dataset group.
#-                dataset_group: DatasetGroup = [
#-                    *result_dict[ds_id],
#-                    *dataset_files,
#-                ]
#-
#-                # Yield the existing batch before adding a dataset
#-                # that would exceed the file-count threshold.
#-                if (
#-                    batch
#-                    and batch_file_count + nfiles > max_files
#-                ):
#-                    yield batch
#-
#-                    batch = []
#-                    batch_file_count = 0
#-
#-                batch.append(dataset_group)
#-                batch_file_count += nfiles
#-
#-                print(
#-                    f"Dataset {ds_id}: {nfiles} files; "
#-                    f"current batch: {batch_file_count} files."
#-                )
#-
#-                # A single dataset may exceed max_files.
#-                # It remains intact and is yielded separately.
#-                if nfiles > max_files:
#-                    yield batch
#-
#-                    batch = []
#-                    batch_file_count = 0
#-
#-            # Detect any records that do not belong to the
#-            # original 200 datasets.
#-            if next_row is not None:
#-                raise RuntimeError(
#-                    f"File records contain an unknown dataset ID: "
#-                    f"{next_row[0]}"
#-                )
#-
#-            # Yield the final incomplete batch.
#-            if batch:
#-                yield batch
#-
#-        finally:
#-            con.close()
#-
#-
#-
#-
#-    @staticmethod
#-    def iter_duckdb_rows(
#-        cursor: duckdb.DuckDBPyConnection,
#-        fetch_size: int,
#-    ) -> Iterator[tuple[str, str]]:
#-        """Fetch DuckDB query results incrementally."""
#-        while True:
#-            rows = cursor.fetchmany(fetch_size)
#-    
#-            if not rows:
#-                break
#-    
#-            yield from rows





    def _dataset_file_globus_paginator(
        self,
        dataset_file: str,
        query_dict_dset: dict,
        dataset_limit: int,  # consistent with the above code
        dataset_offset: int = 0,
    ) -> Generator[list[list[dict[str, Any]]], None, None]:

        base_filters = query_dict_dset.get("filters", [])

        with open(dataset_file, encoding="utf-8") as f:
            for _ in range(dataset_offset):
                if not f.readline():
                    break

            while True:
                dataset_ids = []

                for _ in range(dataset_limit):
                    line = f.readline()
                    if not line:
                        break

                    dataset_id = line.strip()
                    if dataset_id:
                        dataset_ids.append(dataset_id)

                if not dataset_ids:
                    break

                if self.marker is None:
                    self.marker = dataset_offset
                elif not isinstance(self.marker, int):
                    raise ValueError(f"marker shall be int for dataset_file: {self.marker}")


                query_dict_copy = {
                    **query_dict_dset,
                    "filters": [
                        *base_filters,
                        {
                            "field_name": "id",
                            "values": dataset_ids,
                            "type": "match_any",
                        },
                    ],
                }

                query_str = SearchScrollQuery(
                    limit=dataset_limit,
                    additional_fields=query_dict_copy
                )

                yield from self.query_client.paginated.scroll(
                    self.index_id,
                    query_str,
                )
