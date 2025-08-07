#!/bin/bash

# ==============================================================================
# 使用说明
# 1. 在 `INPUT_FILES` 数组中填入您想要对比的 metrics.jsonl 文件路径。
#    这些文件可以是单个 run 的，也可以是之前合并好的 merged_metrics.jsonl。
# 2. 在 `EXPERIMENT_NAMES` 数组中为每个文件指定一个用于图例的名称。
#    !! 注意：两个数组中的元素必须一一对应 !!
# 3. 修改 `output_dir_name` 来指定存放对比图表的文件夹。
# 4. (可选) 调整绘图参数。
# 5. 运行脚本: ./data_process/compare_pipeline.sh
# ==============================================================================

# --- 配置区 ---
base_dir="path/to/your/base/dir"

# ############ (需要检查) 在这里填入要对比的文件和名称 ############
INPUT_FILES=(
    "${base_dir}/exp/grpo/merged_runs/metrics.jsonl"
    "${base_dir}/exp/dapo/merged_runs/metrics.jsonl"
    "${base_dir}/exp/ppo/merged_runs/metrics.jsonl"
)
EXPERIMENT_NAMES=(
    "grpo"
    "dapo"
    "ppo"
)
# ####################################################################

# ############ (需要检查) 对比图表的输出目录名 ############
output_dir_name="comparison_grpo_vs_dapo_vs_ppo"

# 绘图参数
# SMA_WINDOW=15
# EMA_SPAN=5
# ANNOTATE_FLAG="--annotate" # 如果需要标注，请取消此行的注释
# HIDE_ORIGINAL_FLAG="--hide-original" # 如果只想看平滑曲线，请取消此行的注释

# --- 派生路径 ---
output_dir="${base_dir}/exp/${output_dir_name}"

# --- 脚本路径 ---
COMPARE_SCRIPT_PATH="${base_dir}/data_process/compare_plots.py"

# --- 检查区 ---
if [ ! -f "$COMPARE_SCRIPT_PATH" ]; then
    echo "错误: 对比绘图脚本未找到: $COMPARE_SCRIPT_PATH"
    exit 1
fi

if [ ${#INPUT_FILES[@]} -ne ${#EXPERIMENT_NAMES[@]} ]; then
    echo "错误: INPUT_FILES 和 EXPERIMENT_NAMES 数组的元素数量不匹配。"
    exit 1
fi

# --- 执行区 ---

# 1. 构建 --input 参数列表
input_args=()
for i in "${!INPUT_FILES[@]}"; do
    file_path="${INPUT_FILES[$i]}"
    exp_name="${EXPERIMENT_NAMES[$i]}"
    
    if [ ! -f "$file_path" ]; then
        echo "警告: 输入文件未找到，将从对比中忽略: $file_path"
        continue
    fi
    
    input_args+=("--input" "$file_path" "$exp_name")
done

if [ ${#input_args[@]} -eq 0 ]; then
    echo "错误: 没有找到任何有效的输入文件进行对比。"
    exit 1
fi

# 2. 执行对比绘图脚本
echo "==================== 开始执行对比绘图 ===================="
python3 "$COMPARE_SCRIPT_PATH" \
    "${input_args[@]}" \
    -o "$output_dir" \
    ${HIDE_ORIGINAL_FLAG:-}
    # --ema_span ${EMA_SPAN} \
    # --sma_window ${SMA_WINDOW} \
    # ${ANNOTATE_FLAG:-}

if [ $? -ne 0 ]; then
    echo "对比绘图脚本执行失败。"
    exit 1
fi

echo ""
echo "对比流水线执行完毕！"
echo "生成的对比图表目录: ${output_dir}"