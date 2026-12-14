# 从保存的样本重算 AtomMovr 六组对照

从本目录执行。以下命令在临时目录重算作者归档和本地仿真两列，保留历史结果，不生成新样本。各图的模型、预算和结论见[图 2a](ATOMMOVR_FIG2A_COMPARISON.md)、[图 2b](ATOMMOVR_FIG2B_COMPARISON.md)、[图 3 和表 1](ATOMMOVR_FIG3_COMPARISON.md)、[图 4](ATOMMOVR_COMPARISON.md)、[图 5c](ATOMMOVR_FIG5C_COMPARISON.md)、[图 5d、e](ATOMMOVR_FIG5DE_COMPARISON.md)。

六组均保留初态池和运行记录。图 3 的配置在 `run.json` 的 `config` 下，其余另有 `config.json`。图 2a、2b、5d/e 直接读取合并后的 `shots.npz`。图 3、4、5c 分别用 ZIP 保留 300 个分块、400 个网格点和 240 个批次的原始 JSON，解压后目录结构与当次运行一致。图 4 和 5c 还保留合并后的 `arrays.npz`。

## 取得固定版本和论文数据

使用 Python 3.11。依赖文件中的可编辑安装路径相对于临时目录。六份 NetCDF 来自[固定提交](https://github.com/bernienlab/atommovr/tree/cca2553985bb9d81b19cae9b83074df4816502f9/data)，图 3 的下界另需[论文 SVG](https://arxiv.org/html/2508.02670v2/Fig_3_final.svg)。原统计脚本会逐份核对 SHA256。仅重算统计时无需编译 PPSU2023。

```sh
set -e
work=$(mktemp -d)
py="$work/venv/bin/python"
python3.11 -m venv "$work/venv"
up="$work/third_party/atommovr"
git clone -q https://github.com/bernienlab/atommovr.git "$up"
git -C "$up" checkout -q cca2553985bb9d81b19cae9b83074df4816502f9
cp requirements-atommovr.lock.txt "$work/"
(cd "$work" && "$py" -m pip install -r requirements-atommovr.lock.txt)
mkdir "$work/ref3"
cp "$up/data/fig3_final_260508.nc" "$work/ref3/"
curl -fsSL https://arxiv.org/html/2508.02670v2/Fig_3_final.svg -o "$work/ref3/Fig_3_final.svg"
```

## 重算两列并比对保存的指标

接着在同一终端执行。图 4 和 5c 调用原脚本的汇总函数，跳过调度仿真的入口。每组末尾用 `cmp` 比对两份 `metrics.json`。跨平台若拟合末位有差异，可逐项查看文件。运行时间和临时路径不参与比较。

```sh
for f in 2a 2b 3 4 5c 5de; do
  date_run=20261210
  date_ref=20261210
  case "$f" in
    4) date_run=20261106; date_ref=20261106 ;;
    5c) date_ref=20261106 ;;
  esac
  src="results/atommovr-fig$f-$date_run"
  ref="$work/ref$f"
  out="$work/out$f"
  mkdir "$out"
  cp "$src/run.json" "$out/"
  case "$f" in
    2a|2b|5de)
      cp "$src/shots.npz" "$out/"
      source_file="fig${f}_final_260505.nc"
      if [ "$f" = 5de ]; then source_file=fig5de_260513.nc; fi
      "$py" "scripts/compare_atommovr_fig$f.py" author-data \
        --source "$up/data/$source_file" --output "$ref"
      "$py" "scripts/compare_atommovr_fig$f.py" compare --author-dir "$ref" --output "$out" ;;
    3)
      "$py" -m zipfile -e "$src/shots.zip" "$out"
      "$py" scripts/compare_atommovr_fig3.py "$ref" "$out" ;;
    4)
      "$py" scripts/run_atommovr_fig4.py author-data \
        --source "$up/data/fig4_final_260505.nc" --output "$ref"
      "$py" -m zipfile -e "$src/points.zip" "$out"
      PYTHONPATH="scripts:${PYTHONPATH-}" "$py" -c 'import sys
from pathlib import Path
from run_atommovr_fig4 import aggregate
aggregate(Path(sys.argv[1]))' "$out"
      "$py" scripts/compare_atommovr_fig4.py --author "$ref" --fresh "$out" --output "$out/comparison" ;;
    5c)
      "$py" scripts/run_atommovr_fig5c.py author-data \
        --source "$up/data/fig5c_final_260507.nc" --output "$ref"
      "$py" -m zipfile -e "$src/batches.zip" "$out"
      PYTHONPATH="scripts:${PYTHONPATH-}" "$py" -c 'import sys
from pathlib import Path
from run_atommovr_fig5c import aggregate
tasks = [(p,b,i,i+25) for p in range(6) for b,i in enumerate(range(0,1000,25))]
aggregate(Path(sys.argv[1]), tasks, 1000, sys.argv[2])' "$out" "$ref/metrics.json" ;;
  esac
  cmp "$ref/metrics.json" "results/atommovr-fig$f-author-$date_ref/metrics.json"
  cmp "$out/metrics.json" "$src/metrics.json"
  echo "Fig. $f OK"
done
```
