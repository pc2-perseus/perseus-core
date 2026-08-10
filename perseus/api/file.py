import pathlib
import os
import urllib.parse
from typing import Annotated

from fastapi import APIRouter, UploadFile, Request, Cookie
from fastapi.responses import FileResponse
from bson import ObjectId

from perseus.datamanager import DatabaseManager, Project
from perseus.state_machine import Event
from perseus.security import get_token_username
from perseus.logger import production_logger, development_logger

file_router: APIRouter = APIRouter()


@file_router.get("/file/{file_id}/{file_name}", tags=["General"])
async def get_file(file_id: str, file_name: str):
    # pylint: disable=C0116
    if file_id[0:5] == "GDPR_":
        return FileResponse(
            path=f"{pathlib.Path(__file__).parent.resolve()}/../temp/{file_id}.zip",
            headers={
                "Content-Disposition": f'inline; filename="{urllib.parse.quote(file_name)}"'
            },
        )
    db_manager = DatabaseManager()
    file = db_manager.get_file(ObjectId(file_id))
    path = (
        f"{pathlib.Path(__file__).parent.resolve()}/../temp/{file_id}-{file.filename}"
    )
    with open(path, "wb") as f:
        f.write(file.read())
    return FileResponse(
        path=path,
        headers={
            "Content-Disposition": f'inline; filename="{urllib.parse.quote(file.filename)}"'
        },
    )


@file_router.get("/file/tags", tags=["General"])
async def get_file_tags():
    db_manager = DatabaseManager()
    all_projects = db_manager.get_items(
        Project, search_filter={"file_tags": {"$ne": {}}}
    )
    if all_projects is None:
        return {"items": []}

    all_tags = set()
    for project in all_projects:
        for tag_list in project.file_tags.values():
            for tag in tag_list:
                all_tags.add(tag)

    items = sorted(all_tags)
    return {"items": items}


@file_router.post("/file/project/{project_id}", tags=["General"])
async def post_file(
    project_id: str,
    file: UploadFile,
    request: Request,
    session: Annotated[str | None, Cookie()] = None,
):
    # pylint: disable=C0116,R1732
    tags = None
    if "tags" in request.query_params and len(request.query_params) > 0:
        tags = request.query_params["tags"].split(",")
    db_manager = DatabaseManager()
    project = db_manager.get_item(Project, oid=project_id)
    if project is None:
        return {"response": False}
    safe_filename = os.path.basename(file.filename)
    if not safe_filename:
        return {"response": False}
    path = f"{pathlib.Path(__file__).parent.resolve()}/../temp/{safe_filename}"
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    with open(path, "wb") as f:
        f.write(file.file.read())
    oid = db_manager.add_associated_file(project, open(path, "rb"), safe_filename, tags)
    if oid is not None:
        production_logger.info(f"File upload successful for project {project_id}")
        development_logger.info(
            f"File uploaded: name={safe_filename}, oid={oid}, tags={tags}, project={project_id}"
        )
        updated_project = db_manager.get_item(Project, oid=project_id)
        if session is not None and updated_project is not None:
            development_logger.info(
                f"Session found, resolving token username for project {project_id}"
            )
            token_username = get_token_username(session)
            if token_username is not None:
                development_logger.info(
                    f"Adding FILE_UPLOAD event for user: {token_username}, file: {safe_filename}"
                )
                updated_project.state_machine.add_event(
                    Event(
                        "FILE_UPLOAD",
                        value="NOTE",
                        comment=f"Uploaded file {safe_filename}{f' ({", ".join(tags)})' if tags is not None and len(tags) > 0 else ''}",
                        by=token_username,
                    )
                )
                db_manager.add_item(updated_project)
    else:
        production_logger.error(f"File upload failed for project {project_id}")
        development_logger.error(
            f"File upload failed: name={safe_filename}, project={project_id}, tags={tags}"
        )
    return {"response": oid is not None}
