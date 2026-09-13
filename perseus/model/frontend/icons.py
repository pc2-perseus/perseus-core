from pydantic import BaseModel, Field


class AllowedIconsResponse(BaseModel):
    icons: list[str] = Field(
        default_factory=list,
        description="Frontend menu item icon names allowed by the API.",
    )
