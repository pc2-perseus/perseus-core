from typing import Any, get_args
import re
import bibtexparser
from bibtexparser.middlewares import (
    LatexDecodingMiddleware,
    MergeNameParts,
    SeparateCoAuthors,
    SplitNameParts,
)
import requests
from datetime import datetime

from perseus.security import CoreRoleName
from perseus.datamanager import (
    DatabaseManager,
    PublicationType,
    Publication,
    PublicationDetails,
    Project,
)
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.logger import development_logger, production_logger

from .BaseService import BaseService
from ..utils import add_cronjob


# Decode LaTeX escapes (umlauts, accents) and turn the author field into a
# list of "Firstname Lastname" strings.
BIBTEX_MIDDLEWARES = [
    LatexDecodingMiddleware(True),
    SeparateCoAuthors(True),
    SplitNameParts(True),
    MergeNameParts(style="first"),
]


class Publications(BaseService):
    @classmethod
    def initialize(cls):
        Publications.add_permission(CoreRoleName.OWNER)
        Publications.add_permission(CoreRoleName.FORMAL_REVIEWER)
        Publications.add_permission(CoreRoleName.TECHNICAL_REVIEWER)
        Publications.add_permission(CoreRoleName.REVIEW_MANAGER)
        Publications.add_permission(CoreRoleName.SUPPORT_L1)
        Publications.add_permission(CoreRoleName.SUPPORT_L2)
        Publications.add_permission(CoreRoleName.SUPPORT_L3)
        Publications.add_permission(CoreRoleName.SCIENTIFIC_SUPPORT)

        get_check_doc = EndpointDocumentation(
            "check", "Health check for the Publications service"
        )
        get_check_doc.add_response(
            200,
            "Service is reachable",
            [],
            {},
        )
        Publications.add_get_documentation(
            get_check_doc,
            "Returns an empty object. Used to check if the service is reachable.",
        )

        post_doc = EndpointDocumentation("add", "Add publication")
        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_oid",
                    EndpointDocumentationPropertyType.STRING,
                ),
                EndpointDocumentationProperty(
                    "ptype",
                    EndpointDocumentationPropertyType.STRING,
                    enum=list(get_args(PublicationType)),
                ),
                EndpointDocumentationProperty(
                    "content",
                    EndpointDocumentationPropertyType.STRING,
                ),
                EndpointDocumentationProperty(
                    "abstract",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_doc.add_response(
            200,
            "Publication was added successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        Publications.add_post_documentation(
            post_doc,
            "Add a new publication to a project. The ptype can either be a DOI or a Bibtex. When you add a DOI the details of the publication are automatically fetched, when you add a Bibtex its details are read from the Bibtex itself. The abstract is optional, only used for a Bibtex and is stored with the publication details of the source 'bibtex'. A Bibtex that does not contain exactly one readable entry is stored without details.",
        )

        def reload_publication_details():
            db_manager = DatabaseManager()
            all_projects = db_manager.get_items(Project)
            if all_projects is None:
                production_logger.info(
                    "Could not reload publication details - failed to fetch projects"
                )
            for project in all_projects:
                if len(project.publications) > 0:
                    Publications.get_publication_details(project)

        add_cronjob(reload_publication_details, "0 3 * * 3")

    @classmethod
    def _parse_bibtex(cls, content: str) -> bibtexparser.Library | None:
        """
        Parse a bibtex.

        :param content: The bibtex to parse
        :type content: str
        :return: The parsed bibtex or None if it could not be parsed or does not
            contain exactly one entry
        :rtype: bibtexparser.Library | None
        """
        try:
            library = bibtexparser.parse_string(
                content, append_middleware=BIBTEX_MIDDLEWARES
            )
            if len(library.failed_blocks) > 0:
                development_logger.warning(
                    "Reading a bibtex failed for %s: %s",
                    content,
                    library.failed_blocks[0],
                )
                return None
        except Exception:
            development_logger.warning(
                "Reading a bibtex failed for %s",
                content,
                exc_info=True,
            )
            return None

        if len(library.entries) != 1:
            development_logger.warning(
                "A bibtex did not contain exactly one entry for %s",
                content,
            )
            return None

        return library

    @classmethod
    def _bibtex_details(cls, content: str) -> PublicationDetails | None:
        """
        Read the publication details from the entry of a bibtex.

        :param content: The bibtex to read
        :type content: str
        :return: The details of the bibtex or None if it could not be read
        :rtype: PublicationDetails | None
        """
        library = Publications._parse_bibtex(content)
        if library is None:
            return None

        fields = {
            name.lower(): value.value
            for name, value in library.entries[0].fields_dict.items()
        }

        def field(*names: str) -> str | None:
            for name in names:
                value = fields.get(name)
                if isinstance(value, str) and value.strip() != "":
                    return " ".join(value.split())
            return None

        authors = fields.get("author")
        if isinstance(authors, str):
            authors = authors.split(" and ")

        year = re.search(r"\d{4}", field("year", "date") or "")

        details = PublicationDetails(
            source="bibtex",
            created=datetime.now(),
            title=field("title"),
            authors=(
                [" ".join(author.split()) for author in authors]
                if isinstance(authors, list)
                else []
            ),
            abstract=field("abstract"),
            venue=field("venue", "booktitle", "journal"),
            publisher=field("publisher"),
            year=int(year.group()) if year is not None else None,
            journal=field("journal"),
            bibtex=content,
        )

        if not any(
            [
                details.title,
                details.authors,
                details.abstract,
                details.venue,
                details.publisher,
                details.year,
            ]
        ):
            return None

        return details

    @classmethod
    def get_publication_details(cls, project: Project) -> bool:
        db_manager = DatabaseManager()
        for i in range(len(project.publications)):
            if project.publications[i].type == "doi":
                try:
                    semanticscholar_response = requests.get(
                        f"https://api.semanticscholar.org/graph/v1/paper/{project.publications[i].content}?fields=title,year,abstract,authors,citationCount,venue,citationStyles,journal",
                        timeout=15,
                    )
                    semanticscholar_response.raise_for_status()
                    semanticscholar = semanticscholar_response.json()
                    new_details_item = PublicationDetails(
                        source="semanticscholar",
                        created=datetime.now(),
                        title=(
                            semanticscholar["title"]
                            if "title" in semanticscholar
                            else None
                        ),
                        abstract=(
                            semanticscholar["abstract"]
                            if "abstract" in semanticscholar
                            else None
                        ),
                        venue=(
                            semanticscholar["venue"]
                            if "venue" in semanticscholar
                            else None
                        ),
                        year=(
                            semanticscholar["year"]
                            if "year" in semanticscholar
                            else None
                        ),
                        citation_count=(
                            semanticscholar["citationCount"]
                            if "citationCount" in semanticscholar
                            else None
                        ),
                        journal=(
                            semanticscholar["journal"]["name"]
                            if "journal" in semanticscholar
                            and "name" in semanticscholar["journal"]
                            else None
                        ),
                        bibtex=(
                            semanticscholar["citationStyles"]["bibtex"]
                            if "citationStyles" in semanticscholar
                            and "bibtex" in semanticscholar["citationStyles"]
                            else None
                        ),
                        authors=(
                            [author["name"] for author in semanticscholar["authors"]]
                            if "authors" in semanticscholar
                            else []
                        ),
                    )
                    project.publications[i].details = [
                        details_item
                        for details_item in project.publications[i].details
                        if details_item.source != "semanticscholar"
                    ]
                    project.publications[i].details.append(new_details_item)
                except (
                    ConnectionError,
                    TimeoutError,
                    requests.exceptions.RequestException,
                ):
                    development_logger.warning(
                        "Fetching semanticscholar publication details failed for %s",
                        project.publications[i].content,
                        exc_info=True,
                    )

                try:
                    crossref_response = requests.get(
                        f"https://api.crossref.org/works/{project.publications[i].content}",
                        timeout=15,
                    )
                    crossref_response.raise_for_status()
                    crossref = crossref_response.json()
                    if "message" in crossref:
                        message = crossref["message"]
                        new_details_item = PublicationDetails(
                            source="crossref",
                            created=datetime.now(),
                            publisher=(
                                message["publisher"] if "publisher" in message else None
                            ),
                            title=(message["title"][0] if "title" in message else None),
                            abstract=(
                                message["abstract"] if "abstract" in message else None
                            ),
                            year=(
                                message["published"]["date-parts"][0][0]
                                if "published" in message
                                and "date-parts" in message["published"]
                                else None
                            ),
                            citation_count=(
                                message["is-referenced-by-count"]
                                if "is-referenced-by-count" in message
                                else None
                            ),
                            authors=(
                                [
                                    f"{author['given']} {author['family']}"
                                    for author in message["author"]
                                ]
                                if "author" in message
                                else []
                            ),
                        )
                        project.publications[i].details = [
                            details_item
                            for details_item in project.publications[i].details
                            if details_item.source != "crossref"
                        ]
                        project.publications[i].details.append(new_details_item)
                except (
                    ConnectionError,
                    TimeoutError,
                    requests.exceptions.RequestException,
                ):
                    development_logger.warning(
                        "Fetching crossref publication details failed for %s",
                        project.publications[i].content,
                        exc_info=True,
                    )

            elif project.publications[i].type == "bibtex":
                new_details_item = Publications._bibtex_details(
                    project.publications[i].content
                )
                if new_details_item is not None:
                    previous_details_item = next(
                        (
                            details_item
                            for details_item in project.publications[i].details
                            if details_item.source == "bibtex"
                        ),
                        None,
                    )
                    if (
                        new_details_item.abstract is None
                        and previous_details_item is not None
                    ):
                        new_details_item.abstract = previous_details_item.abstract
                    project.publications[i].details = [
                        details_item
                        for details_item in project.publications[i].details
                        if details_item.source != "bibtex"
                    ]
                    project.publications[i].details.append(new_details_item)

        if len(project.publications) > 0:
            return db_manager.add_item(project) is not None
        return True

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "check":
            return {}
        return {}

    @classmethod
    def handle_post(
        cls,
        path: str,
        project_oid: str | None = None,
        ptype: PublicationType | None = None,
        content: str | None = None,
        abstract: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        if path == "add":
            if project_oid is None or ptype is None or content is None:
                return {"result": False}
            db_manager = DatabaseManager()
            project = db_manager.get_item(Project, oid=project_oid)
            if project is None:
                return {"result": False}
            if ptype == "doi":
                content = content.replace("https://doi.org/", "")
                content = content.replace("http://doi.org/", "")
                content = content.replace("doi.org/", "")
                content = content.strip()
            publication = Publication(type=ptype, content=content)
            if (
                ptype == "bibtex"
                and isinstance(abstract, str)
                and abstract.strip() != ""
            ):
                publication.details.append(
                    PublicationDetails(
                        source="bibtex",
                        created=datetime.now(),
                        abstract=abstract.strip(),
                    )
                )
            project.publications.append(publication)

            return {"result": Publications.get_publication_details(project)}
        return {"result": False}
