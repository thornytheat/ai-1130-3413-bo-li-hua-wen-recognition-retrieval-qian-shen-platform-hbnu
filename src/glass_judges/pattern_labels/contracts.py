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


POLICY = "按签审目录匹配纹样编码，精确吻合二分，同族一分，未知目录保留缺证；基准版本随页传递。"
STAGE = "pattern_labels"


class EligiblePairsValueItem(TypedDict):
    baseline: StrictStr
    baseline_version: StrictStr
    blind: StrictBool
    candidate: StrictStr
    comparison: StrictStr
    era: StrictStr
    reference: StrictStr


class PatternsValueItem(TypedDict):
    code: StrictStr
    family: StrictStr


class PatternLabels(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    eligible_pairs: list[EligiblePairsValueItem]
    patterns: list[PatternsValueItem]

    @model_validator(mode="after")
    def check_document(self) -> Self:
        if not (len({r["code"] for r in self.patterns}) == len(self.patterns)):
            raise ValueError("纹样目录编码不得重复")
        if not (all(p["family"].strip() and p["code"].strip() for p in self.patterns)):
            raise ValueError("可识别纹样目录必须包含纹族和编码")
        if not (
            len({r["comparison"] for r in self.eligible_pairs})
            == len(self.eligible_pairs)
        ):
            raise ValueError("纹样审阅页只允许进入一次实评")
        if not (all(row["blind"] for row in self.eligible_pairs)):
            raise ValueError("进入纹样打分的对照页必须保持盲审")
        if not (all(r["baseline_version"].strip() for r in self.eligible_pairs)):
            raise ValueError("进入纹样打分的对照页须标明基准版本")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        super().__init__(STAGE + " 输入无效")
        self.stage, self.fields = STAGE, fields


def decode(values: Mapping) -> PatternLabels:
    try:
        return PatternLabels.model_validate(values)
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
    model = PatternLabels.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
