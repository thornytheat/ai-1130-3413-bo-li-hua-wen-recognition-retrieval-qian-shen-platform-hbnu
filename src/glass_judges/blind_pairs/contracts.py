from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    StrictBool,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import TypedDict


POLICY = "仅将证据完整、来源遮蔽的双自测记录纳入盲审。"
STAGE = "blind_pairs"


class BlindValueItem(TypedDict):
    baseline: StrictStr
    blind: StrictBool
    candidate: StrictStr
    comparison: StrictStr
    era: StrictStr
    reference: StrictStr


class BlindPairs(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    blind: list[BlindValueItem]

    @model_validator(mode="after")
    def check_document(self) -> Self:
        if not (len({x["comparison"] for x in self.blind}) == len(self.blind)):
            raise ValueError("划样盲审编号须唯一")
        if not (all(row["comparison"].strip() for row in self.blind)):
            raise ValueError("每张盲审页必须有追踪编号")
        if not (all(len(r["comparison"]) <= 80 for r in self.blind)):
            raise ValueError("盲审编号应在扫描页索引范围内")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        super().__init__(STAGE + " 输入无效")
        self.stage, self.fields = STAGE, fields


def decode(values: Mapping) -> BlindPairs:
    try:
        return BlindPairs.model_validate(values)
    except ValidationError as error:
        issues = [
            dict(
                field=".".join(map(str, item["loc"])) or "business_data",
                kind=item["type"],
            )
            for item in error.errors(
                include_input=False, include_context=False, include_url=False
            )
        ]
        for item, issue in zip(error.errors(include_input=False), issues, strict=True):
            if not item["loc"]:
                issue["detail"] = item["msg"]
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = BlindPairs.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
