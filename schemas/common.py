from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class ApiModel(BaseModel):
    """Base for API DTOs.

    Python field names are `snake_case` (project style) while the wire format is
    `camelCase`, matching the JSON the C# monolith produced for the frontend.
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
