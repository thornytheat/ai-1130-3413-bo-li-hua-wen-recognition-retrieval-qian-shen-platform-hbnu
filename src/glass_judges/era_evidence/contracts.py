from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import TypedDict


POLICY = "以年代与基准版本分区核对证据数和退化页数，独立保留全部候选误配页。"
STAGE = "era_evidence"


class VerdictsValueItem(TypedDict):
    baseline: StrictStr
    baseline_credit: StrictInt
    baseline_version: StrictStr
    candidate: StrictStr
    candidate_credit: StrictInt
    comparison: StrictStr
    delta: StrictInt
    era: StrictStr
    misidentified: StrictBool
    reference: StrictStr
    result: StrictStr


class EraEvidence(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    verdicts: list[VerdictsValueItem]
    min_pair_count: StrictInt
    allowed_losses: StrictInt

    @model_validator(mode="after")
    def check_document(self) -> Self:
        if not (self.min_pair_count >= 1 and self.allowed_losses >= 0):
            raise ValueError("分区样本数为正且最大退化数非负")
        if not (all(r["result"] in ("win", "loss", "tie") for r in self.verdicts)):
            raise ValueError("旧料对照页只能记录胜负或平")
        if not (len({r["comparison"] for r in self.verdicts}) == len(self.verdicts)):
            raise ValueError("不允许重复计算同一盲审结果")
        if not (
            all(
                row["misidentified"] == (row["reference"] != row["candidate"])
                for row in self.verdicts
            )
        ):
            raise ValueError("误配结论须和金标准纹样一致")
        if not (all(r["baseline_version"].strip() for r in self.verdicts)):
            raise ValueError("成对结果须标明基准版本")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        super().__init__(STAGE + " 输入无效")
        self.stage, self.fields = STAGE, fields


def decode(values: Mapping) -> EraEvidence:
    try:
        return EraEvidence.model_validate(values)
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
    model = EraEvidence.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
