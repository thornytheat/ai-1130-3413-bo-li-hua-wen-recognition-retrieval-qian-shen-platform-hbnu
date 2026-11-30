from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    JsonValue,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import TypedDict


POLICY = "核验年代签审、盲测证据和各基准版本净胜场门槛，按原因签发或退回候选版本。"
STAGE = "inspection_form"


class ErasValueItem(TypedDict):
    baseline_version: StrictStr
    era: StrictStr
    losses: StrictInt
    misfits: list[JsonValue]
    reviewed: StrictInt
    status: StrictStr


class MissingLabelsValueItem(TypedDict):
    comparison: StrictStr
    unknown: list[JsonValue]


class TallyValueItem(TypedDict):
    baseline_version: StrictStr
    loss: StrictInt
    tie: StrictInt
    win: StrictInt


class InspectionForm(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    eras: list[ErasValueItem]
    missing_labels: list[MissingLabelsValueItem]
    unblinded: list[JsonValue]
    reruns: list[JsonValue]
    tally: list[TallyValueItem]
    min_win_advantage: StrictInt
    batch: StrictStr

    @model_validator(mode="after")
    def check_document(self) -> Self:
        if not (self.min_win_advantage >= 0 and self.batch.strip()):
            raise ValueError("签审批次和净胜场要求不合法")
        if not (all(0 <= e["losses"] <= e["reviewed"] for e in self.eras)):
            raise ValueError("年代错配页数不能超出已核验页")
        if not (
            all(e["era"].strip() and e["baseline_version"].strip() for e in self.eras)
        ):
            raise ValueError("年代签审切片须标明年代与基准版本")
        if not (
            len({(r["era"], r["baseline_version"]) for r in self.eras})
            == len(self.eras)
        ):
            raise ValueError("年代签审切片不能重复")
        if not (all(v["baseline_version"].strip() for v in self.tally)):
            raise ValueError("签审表须标明每份胜负的基准版本")
        if not (
            len({v["baseline_version"] for v in self.tally}) == len(self.tally)
        ):
            raise ValueError("同一基准版本的胜负只成账一次")
        if not (
            all(
                min(v["win"], v["loss"], v["tie"]) >= 0 for v in self.tally
            )
        ):
            raise ValueError("签审表须提交完整非负的成对计数")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        super().__init__(STAGE + " 输入无效")
        self.stage, self.fields = STAGE, fields


def decode(values: Mapping) -> InspectionForm:
    try:
        return InspectionForm.model_validate(values)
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
    model = InspectionForm.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
