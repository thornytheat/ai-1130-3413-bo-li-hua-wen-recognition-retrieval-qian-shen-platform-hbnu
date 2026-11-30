> 本地环境准备见 [RUNNING.md](RUNNING.md)。当前执行环境不提供 Docker，不要先尝试 `docker compose`。

# 玻璃花纹识别检索签审台

建筑装饰旧件质检员用它处理压花玻璃纹样检索盲审页，取得含误配证据的纹样检索交接签审页。核验盲审来源，按厂年代与基准版本统计成对优劣与旧料错配，输出可打印的签审单。

## 启动与演示

```bash
docker compose up -d --build --wait
docker compose exec -T app python -m glass_judges.cli issue-inspection --summary
docker compose exec -T app python -m glass_judges.cli issue-inspection --case exception --summary
docker compose exec -T app python -m glass_judges.cli inspect blind_pairs
docker compose exec -T app pytest -q
```

- 接口文档 `http://127.0.0.1:18292/docs`
- 工作台 `http://127.0.0.1:18292/`

调用 `/api/scenarios/regular` 或 `/api/scenarios/exception` 取业务单据，将其中的 `values` 原样 POST 到 `/api/run`。单独执行阶段时，可在接口文档里查看阶段契约。

CLI 的 `--input` 支持 JSON 文件与标准输入 `-`。`--stop-at` 可以在任一阶段停算。可将完整输出保存到文件，再执行 `verify <决策单路径> --input <原单据路径>` 核对。

运行 `compare <原单据路径> <修订单据路径>` 可以得到变更阶段和业务交接动作。HTTP 可将两份单据作为 `original` 和 `amendment` 提交给 `/api/compare`。

[业务规格](docs/SPEC.md)
