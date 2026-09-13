import random
import json
import pathlib
from datetime import datetime, timezone, timedelta

from perseus.config import DEMO_REDUCED_MOCK_DATA
from perseus.datamanager import (
    DatabaseManager,
    Project,
    Person,
    Source,
    Institute,
    ScientificField,
    dfg_classifications,
    ResourceValue,
    LimitValue,
    ComputeProject,
    Publication,
    ResourceUsage,
    Funding,
    PublicInformation,
)

from perseus.state_machine import StateMachine, Choice, Fork, Path, Event
from perseus.services.Publications import Publications
from perseus.mockdata.mock_jobs import mock_jobs
from perseus.mockdata.mock_persons import MUSTERMANN_USERNAME

# The first couple of projects get some jobs and usage attributed to the
# stable demo person, so demo instances always have predictable personal
# usage/jobs data to explore, regardless of how the random project data
# turned out this run.
_MUSTERMANN_PROJECT_COUNT = 2
_MOCK_FUNDING_AGENCIES = ("EU", "DFG", "Paderborn University")
_MOCK_FUNDING_IDENTIFIERS = {
    "EU": "101123456",
    "DFG": "123456789",
}


def global_state_machine() -> StateMachine:
    return StateMachine(
        Path(
            ("InitialState", None),
            ("ComputeProjectRunning", None),
            ("Archive", None),
        )
    )


def _create_public_information(
    index: int,
    title: str,
    description: str,
) -> PublicInformation:
    if index % 3 == 0:
        return PublicInformation(
            approval=True,
            title=f"Public: {title}",
            description=f"Public project description: {description}",
            links=["https://example.org"],
        )

    if index % 3 == 1:
        return PublicInformation(
            approval=False,
            rejection_reason="Public information requires revision.",
            title=title,
            description=description,
        )

    return PublicInformation(
        approval=False,
    )


def _select_project_contacts(all_persons: list[Person]) -> tuple[Person, Person]:
    if not all_persons:
        raise RuntimeError("Mock project generation requires at least one person.")

    titled_persons = [person for person in all_persons if person.title is not None]
    untitled_persons = [person for person in all_persons if person.title is None]

    pi = random.choice(titled_persons or all_persons)
    if random.random() < 0.5:
        return pi, pi
    return pi, random.choice(untitled_persons or all_persons)


def mock_projects():
    db_manager = DatabaseManager()
    all_persons = db_manager.get_items(Person)
    all_institutes = db_manager.get_items(Institute)
    mustermann = next(
        (person for person in all_persons if person.username == MUSTERMANN_USERNAME),
        None,
    )
    now = datetime.now(tz=timezone.utc)

    with open(str(pathlib.Path(__file__).parent) + "/project_sample_titles.json") as f:
        project_sample_data = json.load(f)

    mockdata_count: int = 3 if DEMO_REDUCED_MOCK_DATA else len(project_sample_data) // 4

    for i in range(mockdata_count):
        pi, pc = _select_project_contacts(all_persons)

        demo_user = MUSTERMANN_USERNAME if i < _MUSTERMANN_PROJECT_COUNT else None
        member_ids = list(dict.fromkeys([str(pi.db_id), str(pc.db_id)]))
        member_usernames = list(dict.fromkeys([pi.username, pc.username]))

        if demo_user is not None and mustermann is not None:
            mustermann_id = str(mustermann.db_id)
            if mustermann_id not in member_ids:
                member_ids.append(mustermann_id)
            if mustermann.username not in member_usernames:
                member_usernames.append(mustermann.username)

        # Added a few additional project members from the existing mock persons.
        additional_members = [
            person for person in all_persons if str(person.db_id) not in member_ids
        ]
        additional_member_count = min(
            random.randint(2, 4),
            len(additional_members),
        )

        for member in random.sample(additional_members, k=additional_member_count):
            member_ids.append(str(member.db_id))
            if member.username not in member_usernames:
                member_usernames.append(member.username)

        number_of_followup = random.randint(0, 5)

        source_name = random.choice(["NHR-JARDS", "PC2-JARDS", "PDF-PROPOSAL"])
        foreign_id = random.randint(1000, 8999)
        project_type = random.choice(
            ["test", "small", "small", "normal", "normal", "large", "starter"]
        )

        if project_type == "test" or project_type == "starter":
            number_of_followup = 0

        abbreviation = project_sample_data[i]["abbreviation"]
        title = project_sample_data[i]["title"]
        description = project_sample_data[i]["description"]
        affiliation = random.choice(all_institutes)
        scientific_fields = [
            ScientificField(
                version="2016",
                subject_id=random.choice(list(dfg_classifications["2016"].keys())),
            )
        ]
        if random.random() < 0.5:
            scientific_fields.append(
                ScientificField(
                    version="2016",
                    subject_id=random.choice(list(dfg_classifications["2016"].keys())),
                )
            )

        length = random.choice([1, 1, 1, 1, 1, 1, 2, 3, 4])

        if (
            project_type == "test"
            or project_type == "small"
            or project_type == "starter"
        ):
            length = 1

        predecessor_oid = None

        month = random.randint(1, min(12, now.month + 2))

        for pre in reversed(range(number_of_followup + 1)):
            start = datetime(
                now.year - pre,
                month,
                1,
                0,
                0,
                0,
                0,
                tzinfo=timezone.utc,
            )

            if project_type == "test":
                end = (
                    datetime(
                        start.year,
                        start.month,
                        1,
                        0,
                        0,
                        0,
                        0,
                        tzinfo=timezone.utc,
                    )
                    + timedelta(days=30)
                    - timedelta(seconds=1)
                )
            else:
                end = datetime(
                    start.year + length,
                    start.month,
                    1,
                    0,
                    0,
                    0,
                    0,
                    tzinfo=timezone.utc,
                ) - timedelta(seconds=1)

            source = Source(
                name=source_name,
                foreign_id=foreign_id,
                created=(start - timedelta(days=random.randint(10, 80))),
                is_followup=(pre < number_of_followup),
                predecessor_id=predecessor_oid if (pre < number_of_followup) else None,
                raw={},
            )

            call = f"{str(start.year)}-0{start.month % 4 + 1}"

            foreign_id = foreign_id + random.randint(100, 850)

            requested_resources = []
            granted_resources = []
            requested_limits = []
            granted_limits = []

            if project_type == "test":
                requested_resources.extend(
                    [
                        ResourceValue(
                            resource_id="hades_cpu_core_h",
                            value=200000,
                            start=start,
                            end=end,
                        ),
                        ResourceValue(
                            resource_id="hades_a40_h", value=1000, start=start, end=end
                        ),
                        ResourceValue(
                            resource_id="hades_storage",
                            value=500000000000,
                            start=start,
                            end=end,
                        ),
                    ]
                )
            elif project_type == "small":
                requested_resources.extend(
                    [
                        ResourceValue(
                            resource_id="hades_cpu_core_h",
                            value=random.randint(1, 4) * 1000000,
                            start=start,
                            end=end,
                        ),
                        ResourceValue(
                            resource_id="hades_a40_h",
                            value=random.randint(1, 9) * 1000,
                            start=start,
                            end=end,
                        ),
                        ResourceValue(
                            resource_id="hades_storage",
                            value=random.randint(1, 100) * 1000000000000,
                            start=start,
                            end=end,
                        ),
                    ]
                )
            elif project_type == "starter":
                cluster_id = random.choice(["zeus", "hades", "poseidon"])
                if cluster_id == "zeus":
                    requested_resources.extend(
                        [
                            ResourceValue(
                                resource_id="zeus_cpu_core_h",
                                value=random.randint(1, 10) * 1000000,
                                start=start,
                                end=end,
                            ),
                            ResourceValue(
                                resource_id="zeus_storage",
                                value=random.randint(1, 100) * 1000000000000,
                                start=start,
                                end=end,
                            ),
                        ]
                    )
                elif cluster_id == "hades":
                    requested_resources.extend(
                        [
                            ResourceValue(
                                resource_id="hades_cpu_core_h",
                                value=random.randint(1, 10) * 1000000,
                                start=start,
                                end=end,
                            ),
                            ResourceValue(
                                resource_id="hades_a40_h",
                                value=random.randint(1, 25) * 1000,
                                start=start,
                                end=end,
                            ),
                            ResourceValue(
                                resource_id="hades_storage",
                                value=random.randint(1, 100) * 1000000000000,
                                start=start,
                                end=end,
                            ),
                        ]
                    )
                elif cluster_id == "poseidon":
                    requested_resources.extend(
                        [
                            ResourceValue(
                                resource_id="poseidon_cpu_core_h",
                                value=random.randint(1, 10) * 1000000,
                                start=start,
                                end=end,
                            ),
                            ResourceValue(
                                resource_id="poseidon_h100_h",
                                value=random.randint(1, 25) * 1000,
                                start=start,
                                end=end,
                            ),
                            ResourceValue(
                                resource_id="poseidon_storage",
                                value=random.randint(1, 100) * 1000000000000,
                                start=start,
                                end=end,
                            ),
                        ]
                    )
            else:
                for phase_i in range(length):
                    resource_start = datetime(
                        start.year + phase_i,
                        start.month,
                        start.day,
                        start.hour,
                        start.minute,
                        start.second,
                        start.microsecond,
                        tzinfo=timezone.utc,
                    )
                    resource_end = datetime(
                        start.year + phase_i + 1,
                        start.month,
                        start.day,
                        start.hour,
                        start.minute,
                        start.second,
                        start.microsecond,
                        tzinfo=timezone.utc,
                    ) - timedelta(seconds=1)
                    if project_type == "normal":
                        cluster_id = random.choice(["zeus", "hades", "poseidon"])
                        if cluster_id == "zeus":
                            requested_resources.extend(
                                [
                                    ResourceValue(
                                        resource_id="zeus_cpu_core_h",
                                        value=random.randint(4, 30) * 1000000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                    ResourceValue(
                                        resource_id="zeus_storage",
                                        value=random.randint(10, 250) * 1000000000000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                ]
                            )
                        elif cluster_id == "hades":
                            requested_resources.extend(
                                [
                                    ResourceValue(
                                        resource_id="hades_cpu_core_h",
                                        value=random.randint(4, 30) * 1000000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                    ResourceValue(
                                        resource_id="hades_a40_h",
                                        value=random.randint(10, 50) * 1000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                    ResourceValue(
                                        resource_id="hades_a100_h",
                                        value=random.randint(10, 50) * 1000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                    ResourceValue(
                                        resource_id="hades_storage",
                                        value=random.randint(10, 250) * 1000000000000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                ]
                            )
                        elif cluster_id == "poseidon":
                            requested_resources.extend(
                                [
                                    ResourceValue(
                                        resource_id="poseidon_cpu_core_h",
                                        value=random.randint(4, 30) * 1000000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                    ResourceValue(
                                        resource_id="poseidon_h100_h",
                                        value=random.randint(10, 100) * 1000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                    ResourceValue(
                                        resource_id="poseidon_storage",
                                        value=random.randint(10, 250) * 1000000000000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                ]
                            )
                    elif project_type == "large":
                        cluster_id = random.choice(["zeus", "hades", "poseidon"])
                        if cluster_id == "zeus":
                            requested_resources.extend(
                                [
                                    ResourceValue(
                                        resource_id="zeus_cpu_core_h",
                                        value=random.randint(30, 150) * 1000000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                    ResourceValue(
                                        resource_id="zeus_storage",
                                        value=random.randint(10, 500) * 1000000000000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                ]
                            )
                        elif cluster_id == "hades":
                            requested_resources.extend(
                                [
                                    ResourceValue(
                                        resource_id="hades_cpu_core_h",
                                        value=random.randint(30, 150) * 1000000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                    ResourceValue(
                                        resource_id="hades_a40_h",
                                        value=random.randint(100, 500) * 1000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                    ResourceValue(
                                        resource_id="hades_a100_h",
                                        value=random.randint(100, 500) * 1000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                    ResourceValue(
                                        resource_id="hades_storage",
                                        value=random.randint(10, 500) * 1000000000000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                ]
                            )
                        elif cluster_id == "poseidon":
                            requested_resources.extend(
                                [
                                    ResourceValue(
                                        resource_id="poseidon_cpu_core_h",
                                        value=random.randint(30, 150) * 1000000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                    ResourceValue(
                                        resource_id="poseidon_h100_h",
                                        value=random.randint(100, 500) * 1000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                    ResourceValue(
                                        resource_id="poseidon_storage",
                                        value=random.randint(10, 500) * 1000000000000,
                                        start=resource_start,
                                        end=resource_end,
                                    ),
                                ]
                            )

            requested_limits.extend(
                [
                    LimitValue(
                        limit_id="cores_per_job",
                        value=random.randint(10, 128),
                        start=start,
                        end=end,
                    ),
                    LimitValue(
                        limit_id="mem_per_job",
                        value=random.randint(50, 1000) * 1000000000,
                        start=start,
                        end=end,
                    ),
                ]
            )

            funding_agency = _MOCK_FUNDING_AGENCIES[i % len(_MOCK_FUNDING_AGENCIES)]

            funding = [
                Funding(
                    agency=funding_agency,
                    identifier=_MOCK_FUNDING_IDENTIFIERS.get(funding_agency),
                )
            ]

            public_information = _create_public_information(
                i,
                title,
                description,
            )

            new_project = Project(
                abbreviation=abbreviation,
                title=title,
                description=description,
                project_type=project_type,
                call=call,
                source=source,
                affiliation_id=str(affiliation.db_id),
                principal_investigator_id=str(pi.db_id),
                person_of_contact_id=str(pc.db_id),
                member_ids=member_ids,
                scientific_fields=scientific_fields,
                start=start,
                end=end,
                state_machine=global_state_machine(),
                is_active=start <= now <= end,
                requested_resources=requested_resources,
                requested_limits=requested_limits,
                custom_fields={
                    "principal_investigator": pi.json_repr(),
                    "person_of_contact": pc.json_repr(),
                },
                funding=funding,
                public_information=public_information,
            )

            resource_usages = []

            new_project.state_machine.add_event(
                Event(
                    "InitialState",
                    value="Fetched",
                    comment=f"Fetched project from source {new_project.source.name}",
                    by="PERSEUS",
                    occurred=new_project.source.created
                    + timedelta(seconds=random.randint(5, 500)),
                )
            )
            cur = new_project.source.created + timedelta(hours=random.randint(5, 10))
            if now >= cur:
                new_project.state_machine.add_event(
                    Event(
                        "FILE_UPLOAD",
                        value="NOTE",
                        comment=f"Uploaded file proposal_signed.pdf (signed)",
                        by=demo_user or random.choice(member_usernames),
                        occurred=cur,
                    )
                )
            cur = start
            if now >= cur:
                new_project.state_machine.add_event(
                    Event(
                        "InitalState",
                        value=None,
                        comment=f"Compute project starts",
                        by="PERSEUS",
                        occurred=cur,
                    )
                )
                new_project.is_active = True
                new_project.compute_projects.append(
                    ComputeProject(
                        compute_project_id=new_project.abbreviation,
                        member_ids=member_ids.copy(),
                        custom_fields={
                            "ldap_group": new_project.abbreviation,
                            "slurm_account": new_project.abbreviation,
                            "coordinators": f"{new_project.abbreviation}01",
                            "comment": "",
                        },
                    )
                )
                project_cluster_ids: set[str] = set()
                for rv in new_project.requested_resources:
                    project_cluster_ids.add(rv.resource_id.split("_")[0])
                    partitions = []
                    resource_type = "cumulative"
                    if rv.resource_id.endswith("cpu_core_h"):
                        partitions.extend(["normal", "largemem", "hugemem"])
                    elif not rv.resource_id.endswith("storage"):
                        partitions.extend(["gpu", "devel"])
                    else:
                        resource_type = "snapshot"
                    new_project.granted_resources.append(
                        ResourceValue(
                            resource_id=rv.resource_id,
                            value=rv.value,
                            start=rv.start,
                            end=rv.end,
                            compute_project_id=new_project.abbreviation,
                            partitions=partitions,
                        )
                    )

                    usage_end = rv.start + timedelta(days=1) - timedelta(seconds=1)
                    current_usage_value = 1000
                    if resource_type == "snapshot":
                        current_usage_value = 1000**3 * random.randint(3, 50)
                    dt_now = datetime.now(tz=timezone.utc)
                    while usage_end < rv.end and usage_end < dt_now:
                        if resource_type == "cumulative":
                            usage_start = usage_end - timedelta(days=1)
                            current_usage_value = random.choice(
                                [
                                    0,
                                    0,
                                    0,
                                    0,
                                    0,
                                    rv.value / 720,
                                    rv.value / 500,
                                    rv.value / 360,
                                    rv.value / 180,
                                    rv.value / 100,
                                    rv.value / 80,
                                ]
                            )
                        else:
                            usage_start = usage_end
                            current_usage_value = random.choice(
                                [
                                    current_usage_value,
                                    current_usage_value,
                                    current_usage_value * 1.05,
                                    current_usage_value * 1.05,
                                    current_usage_value * 0.9,
                                    current_usage_value * 1.1,
                                ]
                            )
                        resource_usages.append(
                            ResourceUsage(
                                project_oid="",
                                compute_project_id=new_project.abbreviation,
                                resource_id=rv.resource_id,
                                start=usage_start,
                                end=usage_end,
                                value=current_usage_value,
                                user=demo_user or random.choice(member_usernames),
                            )
                        )
                        usage_end = usage_end + timedelta(days=1)

                for lv in new_project.requested_limits:
                    new_project.granted_limits.append(
                        LimitValue(
                            limit_id=lv.limit_id,
                            value=lv.value,
                            start=lv.start,
                            end=lv.end,
                        )
                    )
            cur = end
            if now >= cur:
                new_project.state_machine.add_event(
                    Event(
                        "ComputeProjectRunning",
                        value=None,
                        comment=f"Compute project ends",
                        by="PERSEUS",
                        occurred=cur,
                    )
                )
            cur = end + timedelta(days=13)
            pub_flag = False
            if now >= cur:
                if random.random() > 0.05:
                    pub_flag = True
                    new_project.state_machine.add_event(
                        Event(
                            "FILE_UPLOAD",
                            value="NOTE",
                            comment=f"Uploaded file report.pdf (report)",
                            by=demo_user or random.choice(member_usernames),
                            occurred=cur - timedelta(seconds=1),
                        )
                    )
                    if random.random() > 0.40:
                        doi = [
                            "10.1103/PhysRev.140.A1133",
                            "10.1002/j.1538-7305.1948.tb01338.x",
                            "10.1002/andp.19053221004",
                            "10.1038/171737a0",
                            "10.1112/plms/s2-42.1.230",
                            "10.1002/andp.19013090310",
                            "10.1109/84.128057",
                        ]

                        new_project.publications.append(
                            Publication(type="doi", content=random.choice(doi))
                        )

            predecessor_oid = str(db_manager.add_item(new_project))

            for u in resource_usages:
                u.project_oid = predecessor_oid
                db_manager.add_item(u)

            if new_project.compute_projects:
                mock_jobs(
                    db_manager,
                    project_oid=predecessor_oid,
                    compute_project_id=new_project.abbreviation,
                    abbreviation=new_project.abbreviation,
                    cluster_ids=project_cluster_ids,
                    start=start,
                    end=min(end, now),
                    guaranteed_user=demo_user,
                    usernames=member_usernames,
                )

            db_manager.add_associated_file(
                db_manager.get_item(Project, predecessor_oid),
                open(str(pathlib.Path(__file__).parent) + "/sample.pdf", "rb"),
                "proposal.pdf",
                ["proposal"],
            )
            db_manager.add_associated_file(
                db_manager.get_item(Project, predecessor_oid),
                open(str(pathlib.Path(__file__).parent) + "/sample.pdf", "rb"),
                "proposal_signed.pdf",
                ["signed"],
            )
            db_manager.add_associated_file(
                db_manager.get_item(Project, predecessor_oid),
                open(str(pathlib.Path(__file__).parent) + "/sample.jpg", "rb"),
                "image.pdf",
                ["image"],
            )

            if pub_flag:
                db_manager.add_associated_file(
                    db_manager.get_item(Project, predecessor_oid),
                    open(str(pathlib.Path(__file__).parent) + "/sample.pdf", "rb"),
                    "report.pdf",
                    ["report"],
                )
                # Publications.get_publication_details(
                #    db_manager.get_item(Project, predecessor_oid)
                # )
