from perseus.datamanager import DatabaseManager, EmailTemplate, EmailTemplateType


def mock_email_templates():
    db_manager = DatabaseManager()

    email_templates = [
        EmailTemplate(
            template_id="new_project",
            name="New Project",
            email_template_type=EmailTemplateType.INTERNAL,
            content="Hello,<br><br>a new project named '{project.title}' ({project.abbreviation}) was created.<br><br>The PI is {pi.title} {pi.firstname} {pi.lastname}. The PC is {pc.firstname} {pc.lastname}.<br><br>The project requests the following resources:<br>{requested_resource_list}<br><br>Please check it in PERSEUS.",
        ),
        EmailTemplate(
            template_id="create_project",
            name="Project Created",
            email_template_type=EmailTemplateType.EXTERNAL,
            content="{greeting}<br><br>your new project named <b>'{project.title}'</b> ({project.abbreviation}) was created. It will now be checked.<br><br>We will come back to you soon.<br><br>Best regards,<br>PERSEUS",
        ),
        EmailTemplate(
            template_id="project_granted",
            name="Project Granted",
            email_template_type=EmailTemplateType.EXTERNAL,
            content="{greeting}<br><br>your project <b>'{project.title}'</b> has been accepted!<br><br>We granted you the following ressources:{granted_resource_list}<br><br><br>Best regards,<br>PERSEUS",
        ),
    ]

    for template in email_templates:
        db_manager.add_item(template)
