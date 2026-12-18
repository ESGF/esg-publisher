

def configure_kerchunk():
    need_process = False
    filter_frequency = self.argdict.get("kerchunk").get("filter_frequency", None)

    if isinstance(filter_frequency, str):
        if filter_frequency in cmip7_frequency:
            filters = cmip7_frequency[cmip7_frequency.index(filter_frequency):]
        else:
            filters = None
    else:
        filters = cmip7_frequency[cmip7_frequency.index("mon"):]

    if filters is not None:
        for filter_id in filters:
            if filter_id in time_frequency:
                need_process = True
                break

    if need_process:
        try:
            self.publog.info(f"kerchunk generation: {self.fullmap}")

            data_roots = self.config.get('data_roots')
            if data_roots is None:
                raise ValueError("missing data_roots in yaml file")

            data_node = self.data_node
            if data_node is None:
                raise ValueError("missing data_node in yaml file")

            kc_config = {
                "data_node": data_node,
                "data_roots": data_roots,
                "kerchunk": self.config.get("kerchunk"),
            }

            kc_result = generate_kerchunk_for_entry(
                self.dataset_rec,
                f"{dataset_id}.v{str(version)}",
                kc_config,
                mf_cat.records[0].project,
                "cfg",
                type_conversion=False,
            )

            return kc_result.kc_file_url
        except Exception as e:
            self.publog.info(f"kerchunk generation failed: {self.fullmap} with {e}")