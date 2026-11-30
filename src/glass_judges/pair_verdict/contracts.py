from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import TypedDict


POLICY = "逐页生成成对裁决及候选误配说明，平局保留但不计胜或负；胜负按基准版本分别成账。"
STAGE = "pair_verdict"


class ComparedValueItem(TypedDict):
    baseline: StrictStr
    baseline_credit: StrictInt
    baseline_version: StrictStr
    candidate: StrictStr
    candidate_credit: StrictInt
    comparison: StrictStr
    era: StrictStr
    reference: StrictStr


class PairVerdict(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    compared: list[ComparedValueItem]

    @model_validator(mode="after")
    def check_document(self) -> Self:
        if not (
            all(
                0 <= x["candidate_credit"] <= 2 and 0 <= x["baseline_credit"] <= 2
                for x in self.compared
            )
        ):
            raise ValueError("纹样分只能为零至二")
        if not (len({r["comparison"] for r in self.compared}) == len(self.compared)):
            raise ValueError("一组成对打分只支持一页盲审")
        if not (all(r["era"].strip() for r in self.compared)):
            raise ValueError("成对结果须有制造年代分区")
        if not (all(r["baseline_version"].strip() for r in self.compared)):
            raise ValueError("成对打分须标明基准版本")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        super().__init__(STAGE + " 输入无效")
        self.stage, self.fields = STAGE, fields


def decode(values: Mapping) -> PairVerdict:
    try:
        return PairVerdict.model_validate(values)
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
    model = PairVerdict.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
