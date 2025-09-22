from typing import Any

from perseus.datamanager import DatabaseManager, EmailTemplate, Project
from perseus.datamanager.EmailTemplate import EmailTemplateType

from perseus.security import CoreRoleName
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from .BaseService import BaseService


class EmailTemplateManager(BaseService):
    @classmethod
    def initialize(cls):
        EmailTemplateManager.add_permission(CoreRoleName.OWNER)
        EmailTemplateManager.add_permission(CoreRoleName.CLUSTER_ADMIN)
        EmailTemplateManager.add_permission(CoreRoleName.ALLOCATION_BOARD_MEMBER)
        EmailTemplateManager.add_frontend_menu_item("Email Template Manager", "Email")

        get_doc = EndpointDocumentation("all", "Get all email templates")
        get_doc.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "templates",
                    EndpointDocumentationPropertyType.ARRAY,
                    templates=EndpointDocumentationProperty(
                        "templates",
                        EndpointDocumentationPropertyType.ARRAY,
                    ),
                ),
            ],
            {
                "templates": [
                    {
                        "_id": "6sd887aa074764742871aaff",
                        "template_id": "welcome_mail",
                        "name": "User welcome mail",
                        "content": "{greeting}\n\nProject start: {projectstart}\n\nProject end: {projectend}",
                        "email_template_type": "EXTERNAL",
                    },
                    {
                        "_id": "029saddfsad757882872asddg",
                        "template_id": "archive_mail",
                        "name": "Archiving your project",
                        "content": "{greeting}\n\nYour project {project.abbreviation} will be archived on {projectend}",
                        "email_template_type": "EXTERNAL",
                    },
                ]
            },
        )
        get_specific_doc = EndpointDocumentation(
            "{template_oid}", "Fetch a specific template using the object id"
        )
        get_specific_doc.add_parameter(
            EndpointDocumentationParameter(
                "template_oid",
                description="The object id of the email template",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            ),
        )
        get_specific_doc.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "object",
                    EndpointDocumentationPropertyType.OBJECT,
                    properties=[
                        EndpointDocumentationProperty(
                            "_id",
                            EndpointDocumentationPropertyType.STRING,
                        ),
                        EndpointDocumentationProperty(
                            "template_id",
                            EndpointDocumentationPropertyType.STRING,
                        ),
                        EndpointDocumentationProperty(
                            "name",
                            EndpointDocumentationPropertyType.STRING,
                        ),
                        EndpointDocumentationProperty(
                            "content",
                            EndpointDocumentationPropertyType.STRING,
                        ),
                        EndpointDocumentationProperty(
                            "email_template_type",
                            EndpointDocumentationPropertyType.STRING,
                        ),
                    ],
                ),
            ],
            {
                "_id": "6sd887aa074764742871aaff",
                "template_id": "welcome_mail",
                "name": "User welcome mail",
                "content": "{greeting}\n\nProject start: {projectstart}\n\nProject end: {projectend}",
                "email_template_type": "EXTERNAL",
            },
        )
        get_format_doc = EndpointDocumentation(
            "format",
            "format the given email template using the project data from given project",
        )
        get_format_doc.add_parameter(
            EndpointDocumentationParameter(
                "format_email_template",
                description="The email template to be formatted",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            ),
        )
        get_format_doc.add_parameter(
            EndpointDocumentationParameter(
                "format_project",
                description="The project with the project information that should format the template",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            ),
        )
        get_format_doc.add_response(
            200,
            "Action was completed successfully",
            [
                EndpointDocumentationProperty(
                    "object",
                    EndpointDocumentationPropertyType.OBJECT,
                    properties=[
                        EndpointDocumentationProperty(
                            "_id",
                            EndpointDocumentationPropertyType.STRING,
                        ),
                        EndpointDocumentationProperty(
                            "template_id",
                            EndpointDocumentationPropertyType.STRING,
                        ),
                        EndpointDocumentationProperty(
                            "name",
                            EndpointDocumentationPropertyType.STRING,
                        ),
                        EndpointDocumentationProperty(
                            "content",
                            EndpointDocumentationPropertyType.STRING,
                        ),
                        EndpointDocumentationProperty(
                            "email_template_type",
                            EndpointDocumentationPropertyType.STRING,
                        ),
                    ],
                ),
            ],
            {
                "_id": "029saddfsad757882872asddg",
                "template_id": "archive_mail",
                "name": "Archiving your project",
                "content": "Dear Prof. Dr. Erika Mustermann and Max Mustermann\n\nYour project hpc-prf-abc will be archived on 30.11.2025",
                "email_template_type": "EXTERNAL",
            },
        )

        post_new_doc = EndpointDocumentation(
            "new",
            "Add a new email template",
            EmailTemplate.openapi_documentation_property(property_name="data"),
        )
        post_new_doc.add_response(
            200,
            "Action was completed",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        post_validate_doc = EndpointDocumentation(
            "validate",
            "Validate email content with a whitelist of HTML tags and attributes",
        )
        post_validate_doc.add_response(
            200,
            "Action was completed",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )
        post_validate_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "email_template_content",
                    EndpointDocumentationPropertyType.STRING,
                ),
                EndpointDocumentationProperty(
                    "format_email_template",
                    EndpointDocumentationPropertyType.STRING,
                ),
            ],
        )

        post_update_doc = EndpointDocumentation(
            "{template_oid}",
            "Update email template",
            EmailTemplate.openapi_documentation_property(property_name="data"),
        )
        post_update_doc.add_parameter(
            EndpointDocumentationParameter(
                "template_oid",
                description="The object id of the email template",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            ),
        )
        post_update_doc.add_response(
            200,
            "Action was completed",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        delete_doc = EndpointDocumentation("{template_oid}", "Delete an email template")
        delete_doc.add_parameter(
            EndpointDocumentationParameter(
                "template_oid",
                description="The object id of the email template",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            ),
        )
        delete_doc.add_response(
            200,
            "Action was completed",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        EmailTemplateManager.add_get_documentation(get_doc)
        EmailTemplateManager.add_get_documentation(get_specific_doc)
        EmailTemplateManager.add_get_documentation(get_format_doc)
        EmailTemplateManager.add_post_documentation(
            post_new_doc,
            "Creates a new email template. It is a good practice to validate the template content via /validate endpoint before submitting it.",
        )
        EmailTemplateManager.add_post_documentation(post_validate_doc)
        EmailTemplateManager.add_post_documentation(
            post_update_doc,
            "Updates an existing email template. It is a good practice to validate the template content via /update endpoint before submitting it.",
        )
        EmailTemplateManager.add_delete_documentation(delete_doc)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:

        db_manager = DatabaseManager()
        mail_template = db_manager.get_item(EmailTemplate, oid=path)

        # return a specific email template if oid is given
        if isinstance(mail_template, EmailTemplate):
            mail_template_json = mail_template.json_repr()
            return mail_template_json

        # return all existing email templates
        if path == "all":
            all_templates = db_manager.get_items(EmailTemplate)

            if all_templates is None:
                return {"result": False}

            templates = []
            for template in all_templates:
                template_dict = template.json_repr()
                templates.append(template_dict)

            return {"templates": templates}
        elif path == "format":
            format_project = kwargs.get("format_project", None)
            format_email_template = kwargs.get("format_email_template", None)
            if format_project is None or format_email_template is None:
                return {"result": False}

            project = db_manager.get_item(Project, oid=format_project)
            if isinstance(project, Project):
                email_template = db_manager.get_item(
                    EmailTemplate, oid=format_email_template
                )
                if isinstance(email_template, EmailTemplate):
                    try:
                        email_template = email_template.format_email_template(project)
                    except AttributeError as e:
                        # could not format email template content -> An attribute does not exists?
                        return {"result": False, "reason": str(e)}

                    return email_template.json_repr()

                return {"result": False}

        return {"result": False}

    @classmethod
    def handle_post(
        cls,
        path: str,
        template_id: str | None = None,
        name: str | None = None,
        content: str | None = None,
        email_template_type: str = "EXTERNAL",
        **kwargs
    ) -> dict[str, Any]:

        db_manager = DatabaseManager()

        mail_template = db_manager.get_item(EmailTemplate, oid=path)
        # Mail template using object id found. Update existing one
        if isinstance(mail_template, EmailTemplate):
            if template_id is not None:
                mail_template.template_id = template_id
            if name is not None:
                mail_template.name = name
            if content is not None:
                mail_template.content = content
            if email_template_type is not None:
                mail_template.email_template_type = EmailTemplateType(
                    email_template_type
                )
            oid = db_manager.add_item(mail_template)
            return {"result": True, "_id": str(oid)}

        elif path == "new":
            if name is None or content is None:
                return {"result": False}

            try:
                mail_template = EmailTemplate(
                    template_id=template_id,
                    name=name,
                    content=content,
                    email_template_type=EmailTemplateType(email_template_type),
                )
                oid = db_manager.add_item(mail_template)
            except ValueError:
                # EmailTemplateType not correct?
                return {"result": False}

            return {"result": True, "content": {"_id": str(oid)}}

        elif path == "validate":
            validate_email_template = kwargs.get("email_template_content", None)
            if validate_email_template is None:
                return {"result": False}

            return {"result": EmailTemplate.validate_html(validate_email_template)}

        return {"result": False}

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:

        db_manager = DatabaseManager()
        mail_template = db_manager.get_item(EmailTemplate, oid=path)

        if isinstance(mail_template, EmailTemplate):
            delete_template = db_manager.delete_item(mail_template)
            if delete_template is True:
                return {"result": True}

        return {"result": False}
