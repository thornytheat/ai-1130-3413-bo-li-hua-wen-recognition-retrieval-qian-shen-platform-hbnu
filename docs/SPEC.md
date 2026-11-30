# 玻璃花纹识别检索签审台 · 业务规格

核验盲审来源，按厂年代与基准版本统计成对优劣与旧料错配，输出可打印的签审单。

建筑装饰旧件质检员使用 `result.decision` 处理压花玻璃纹样检索盲审页。最终交付为含误配证据的纹样检索交接签审页。

有效请求的业务拒绝在结果体保留原因与交接动作。格式错误返回 422。输入时间使用样例所列业务日序或相对分钟，窗口结束点采用各阶段声明的比较方式。运行凭证按规范化 UTF-8 JSON 计算摘要，可用 `verify` 核对。

旧目录换版后，同一批可混入换版前后（`baseline_version` 不同）的盲审页与晚到的补测记录一起复核；两个基准的胜负分别成账，不混成一份净胜结果。来源未遮蔽或缺纹样证据的页不计入净胜；同一盲审页的补测重记只保留首份计分；某基准版本分区页数不足时不得拿另一版本凑门槛。

## 决策阶段

### blind_pairs

仅将证据完整、来源遮蔽的双自测记录纳入盲审；同一盲审页的补测重记只保留首份，不重复计分。

输入字段 `blind`。
  
对账字段 `eligible_pairs.0.comparison`、`unblinded`、`reruns`。

### pattern_labels

按签审目录匹配纹样编码，精确吻合二分，同族一分，未知目录保留缺证；基准版本随页传递。

输入字段 `eligible_pairs`、`patterns`。
  
对账字段 `compared.0.candidate_credit`、`compared.1.candidate_credit`、`missing_labels`。

### pair_verdict

逐页生成成对裁决及候选误配说明，平局保留但不计胜或负；胜负按基准版本分别成账。

输入字段 `compared`。
  
对账字段 `tally.0.win`、`tally.1.tie`、`verdicts.1.misidentified`。

### era_evidence

以年代与基准版本分区核对证据数和退化页数，独立保留全部候选误配页；分区页数不足不得跨版本凑数。

输入字段 `verdicts`、`min_pair_count`、`allowed_losses`。
  
对账字段 `eras.0.misfits`、`eras.1.status`。

### inspection_form

核验年代签审、盲测证据和各基准版本净胜场门槛，按原因签发或退回候选版本。

输入字段 `eras`、`missing_labels`、`unblinded`、`reruns`、`tally`、`min_win_advantage`、`batch`。
  
对账字段 `decision`、`handoff.form_id`、`handoff.win_advantage`。
