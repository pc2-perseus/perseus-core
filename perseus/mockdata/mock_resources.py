from perseus.datamanager import DatabaseManager, Cluster, Resource, Limit


def mock_resources():
    db_manager = DatabaseManager()

    clusters = [
        Cluster(id="zeus", name="Zeus"),
        Cluster(id="hades", name="Hades"),
        Cluster(id="poseidon", name="Poseidon"),
    ]
    resources = [
        Resource(
            id="zeus_cpu_core_h",
            cluster_id="zeus",
            name="CPU core hours",
            display_unit="million",
            display_unit_factor=1000000,
            resource_type="cumulative",
        ),
        Resource(
            id="zeus_storage",
            cluster_id="zeus",
            name="Storage",
            display_unit="TB",
            display_unit_factor=1000000000000,
            resource_type="snapshot",
        ),
        Resource(
            id="hades_cpu_core_h",
            cluster_id="hades",
            name="CPU core hours",
            display_unit="million",
            display_unit_factor=1000000,
            resource_type="cumulative",
        ),
        Resource(
            id="hades_storage",
            cluster_id="hades",
            name="Storage",
            display_unit="TB",
            display_unit_factor=1000000000000,
            resource_type="snapshot",
        ),
        Resource(
            id="poseidon_cpu_core_h",
            cluster_id="poseidon",
            name="CPU core hours",
            display_unit="million",
            display_unit_factor=1000000,
            resource_type="cumulative",
        ),
        Resource(
            id="poseidon_storage",
            cluster_id="poseidon",
            name="Storage",
            display_unit="TB",
            display_unit_factor=1000000000000,
            resource_type="snapshot",
        ),
        Resource(
            id="hades_a100_h",
            cluster_id="hades",
            name="NVIDIA A100 GPU hours",
            display_unit="thousand",
            display_unit_factor=1000,
            resource_type="cumulative",
        ),
        Resource(
            id="hades_a40_h",
            cluster_id="hades",
            name="NVIDIA A40 GPU hours",
            display_unit="thousand",
            display_unit_factor=1000,
            resource_type="cumulative",
        ),
        Resource(
            id="poseidon_h100_h",
            cluster_id="poseidon",
            name="NVIDIA H100 GPU hours",
            display_unit="thousand",
            display_unit_factor=1000,
            resource_type="cumulative",
        ),
    ]
    limits = [
        Limit(id="cores_per_job", name="Maximum CPU cores per job"),
        Limit(
            id="mem_per_job",
            name="Maximum memory per job",
            display_unit="GB",
            display_unit_factor=1000000000,
        ),
    ]

    for cluster in clusters:
        db_manager.add_item(cluster)
    for resource in resources:
        db_manager.add_item(resource)
    for limit in limits:
        db_manager.add_item(limit)
