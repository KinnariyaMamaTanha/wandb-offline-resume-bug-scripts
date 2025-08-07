#!/bin/bash

# ==============================================================================
# 使用说明
# 1. 在 `RUN_NAMES` 数组中填入您想要合并的 run 的文件夹名。
#    这些文件夹应该位于 `${base_dir}/exp/${exp_name}/` 目录下。
# 2. 修改 `exp_name` 和 `output_dir_name`。
# 3. (可选) 调整 `SMA_WINDOW`, `EMA_SPAN` 等绘图参数。
# 4. 运行脚本: ./data_process/merge_pipeline.sh
#
# 脚本会合并指定的几个 run 的 metrics.jsonl 文件，然后根据
# 合并后的新文件生成图表。
# ==============================================================================

# --- 配置区 ---
exp_name="grpo"  # ############ (需要检查) 包含各个run的实验名
base_dir="path/to/your/base/dir"

# ############ (需要检查) 在这里填入要合并的 run 的文件夹名称
RUN_NAMES=(
    "offline-run-20250726_113940-xxxxxxxx"
    "offline-run-20250803_092218-yyyyyyyy"
    "offline-run-20250805_120354-zzzzzzzz"
    "offline-run-20250805_121511-zzzzzzzz"
)

# ############ (需要检查) 合并后的数据和图表的输出目录名
output_dir_name="merged_runs"

# 绘图参数
SMA_WINDOW=10
EMA_SPAN=10
# ANNOTATE_FLAG="--annotate" # 如果需要标注，请取消此行的注释
HIDE_ORIGINAL_FLAG="--hide-original" # 如果只想看平滑曲线，请取消此行的注释

# --- 派生路径 ---
exp_dir="${base_dir}/exp/${exp_name}"
output_dir="${base_dir}/exp/${exp_name}/${output_dir_name}"
merged_jsonl_path="${output_dir}/metrics.jsonl"
figs_dir="${output_dir}/figs"

# --- 脚本路径 ---
MERGE_SCRIPT_PATH="${base_dir}/data_process/merge_metrics.py"
PLOT_SCRIPT_PATH="${base_dir}/data_process/plot_metrics.py"

# --- 检查区 ---
if [ ! -f "$MERGE_SCRIPT_PATH" ]; then
    echo "错误: 合并脚本未找到: $MERGE_SCRIPT_PATH"
    exit 1
fi
if [ ! -f "$PLOT_SCRIPT_PATH" ]; then
    echo "错误: 绘图脚本未找到: $PLOT_SCRIPT_PATH"
    exit 1
fi

# --- 执行区 ---

# 1. 收集所有需要合并的 metrics.jsonl 文件路径
input_files=()
for run_name in "${RUN_NAMES[@]}"; do
    file_path="${exp_dir}/${run_name}/metrics.jsonl"
    if [ -f "$file_path" ]; then
        input_files+=("$file_path")
    else
        echo "警告: 未找到 metrics.jsonl 文件，已跳过: $file_path"
    fi
done

if [ ${#input_files[@]} -eq 0 ]; then
    echo "错误: 未找到任何有效的 metrics.jsonl 文件进行合并。"
    exit 1
fi

# 2. 执行合并脚本
echo "==================== 步骤 1/2: 合并 metrics.jsonl 文件 ===================="
python3 "$MERGE_SCRIPT_PATH" \
    "${input_files[@]}" \
    -o "$merged_jsonl_path"

if [ $? -ne 0 ]; then
    echo "合并脚本执行失败。"
    exit 1
fi

# 3. 执行绘图脚本
echo ""
echo "==================== 步骤 2/2: 根据合并文件生成图表 ===================="
python3 "$PLOT_SCRIPT_PATH" \
    "$merged_jsonl_path" \
    "$figs_dir" \
    --sma_window ${SMA_WINDOW} \
    --ema_span ${EMA_SPAN} \
    ${ANNOTATE_FLAG:-} # 如果ANNOTATE_FLAG未设置或为空，则此参数不会被添加
    ${HIDE_ORIGINAL_FLAG:-}

if [ $? -ne 0 ]; then
    echo "绘图脚本执行失败。"
    exit 1
fi

echo ""
echo "流水线执行完毕！"
echo "合并后的数据文件: ${merged_jsonl_path}"
echo "生成的图表目录: ${figs_dir}" 