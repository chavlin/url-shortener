from typing import Annotated

from pydantic import AnyHttpUrl, BaseModel, Field

ShortUrl = Annotated[AnyHttpUrl, Field(max_length=500)]


class ShortURLRequest(BaseModel):
    url: ShortUrl


class ShortURLResponse(BaseModel):
    short_code: str
    long_url: str
