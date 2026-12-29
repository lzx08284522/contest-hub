from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, SecretStr, StringConstraints

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Text = Annotated[str, StringConstraints(max_length=12000)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Input):
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: SecretStr = Field(min_length=10, max_length=128)


class Profile(Input):
    display_name: str = Field(default="", max_length=80)
    school: str = Field(default="", max_length=100)
    grade: str = Field(default="", max_length=40)
    interests: list[Title] = Field(default_factory=list,max_length=40)
    ai_consent: bool = False


class Project(Input):
    title: Title
    description: Text = ""
    status: Literal["planned","active","done"] = "active"


class Record(Input):
    title: Title
    record_type: Literal['image','audio','note','document','inspiration','practice','debug','experiment','reflection','achievement','task','reference'] = 'note'
    pdca_stage: Literal['plan','do','check','act'] | None = None
    decision: Text = ""
    improvement: Text = ""
    verification: Text = ""
    issue_id: UUID | None = None
    occurred_at: AwareDatetime
    raw_text: Text = ""
    project_id: UUID | None = None
    opportunity_id: int | None = Field(default=None,gt=0)
    learning: Text = ""
    problem: Text = ""
    solution: Text = ""
    outcome: Text = ""
    motivation: Text = ""
    objective: Text = ""
    contribution: Text = ""
    reflection: Text = ""
    tags: list[Title] = Field(default_factory=list,max_length=30)
    draft: bool = True


class Event(Input):
    title: Title
    starts_at: AwareDatetime
    kind: Literal["learning","custom","milestone","deadline","activity"] = "custom"
    status: Literal["planned","active","done"] = "planned"
    project_id: UUID | None = None
    record_id: UUID | None = None
    opportunity_id: int | None = Field(default=None,gt=0)


class Goal(Input):
    university: Title
    department: Title
    channel: str = Field(default="",max_length=120)
    admission_year: int | None = Field(default=None,ge=1900,le=2200)
    official_url: str | None = Field(default=None,pattern="^https://",max_length=2048)


class Enrollment(Input):
    opportunity_id: int = Field(gt=0)
    status: Literal["saved","preparing","registered","done"] = "saved"


class Selection(Input):
    records: list[UUID] = Field(min_length=1,max_length=50)
    title: Title = "我的學習歷程"
    style: Literal["academic","tech","creative"] = "academic"
    photos: list[UUID] = Field(default_factory=list,max_length=10)
    format: Literal["pdf","docx"]


def catalog():
    import json
    from .store import ROOT
    contests=json.loads((ROOT/"docs/data/contests.json").read_text("utf8"))["items"]

    extra=json.loads((ROOT/"services/api/activities.json").read_text("utf8"))
    return [dict(r,kind="contest") for r in contests]+extra
