#!/bin/bash

# ==============================================================================
# 使用说明
# 1. 修改 `exp_name` 为您想要处理的实验名称 (例如: dyns, lw, grpo)。
# 2. (可选) 调整 `SMA_WINDOW` 和 `EMA_SPAN` 来控制图表的平滑程度。
# 3. 运行脚本: ./wandb/data_process/pipeline.sh
#
# 脚本会自动查找 `${base_dir}/data/${exp_name}` 下的所有 'offline-run-*'
# 目录，并为每一个 run 执行日志同步、解析和绘图的完整流程。
# ==============================================================================

# --- 配置区 ---
exp_name=grpo  # ############ (需要检查) 实验名称，对应 wandb/data/下的目录名
base_dir="path/to/your/base/dir"

# 绘图参数
SMA_WINDOW=10
EMA_SPAN=5
# ANNOTATE_FLAG="--annotate" # 如果需要标注数据点，请取消此行的注释
HIDE_ORIGINAL_FLAG="--hide-original" # 如果只想看平滑曲线，请取消此行的注释

# --- 执行区 ---

# 检查Python脚本是否存在
PARSER_SCRIPT="${base_dir}/data_process/log_parser.py"
PLOTTER_SCRIPT="${base_dir}/data_process/plot_metrics.py"

if [ ! -f "$PARSER_SCRIPT" ]; then
    echo "错误: 解析脚本未找到: $PARSER_SCRIPT"
    exit 1
fi
if [ ! -f "$PLOTTER_SCRIPT" ]; then
    echo "错误: 绘图脚本未找到: $PLOTTER_SCRIPT"
    exit 1
fi

# 查找指定实验下的所有 offline run 目录
run_dirs=$(find "${base_dir}/data/${exp_name}" -mindepth 1 -maxdepth 1 -type d -name "offline-run-*")

if [ -z "$run_dirs" ]; then
    echo "在 ${base_dir}/data/${exp_name} 中未找到任何 'offline-run-*' 目录。"
    exit 0
fi

for wandb_run_path in $run_dirs; do
    
    run_name=$(basename "$wandb_run_path")
    echo "=============================================================================="
    echo "正在处理 Run: $run_name"
    echo "=============================================================================="

    # 从 'offline-run-20250803_092404-xxxxxxxx' 中提取 run_id
    run_id=$(echo "$run_name" | sed -E 's/offline-run-[0-9]{8}_[0-9]{6}-//')
    
    # 定义输出目录和文件路径
    output_run_dir="${base_dir}/exp/${exp_name}/${run_name}"
    mkdir -p "${output_run_dir}"
    
    input_file="${output_run_dir}/log.txt"
    output_file="${output_run_dir}/metrics.jsonl"
    figs_dir="${output_run_dir}/figs"
    
    # 1. 同步WandB数据，生成原始日志文件
    echo "--> [1/3] 正在同步WandB数据..."
    wandb sync --view --verbose "${wandb_run_path}/run-${run_id}.wandb" > "${input_file}"
    if [ $? -ne 0 ]; then
        echo "WandB同步失败: ${run_name}"
        continue # 跳过这个run
    fi
    echo "原始日志已保存到: ${input_file}"
    
    # 2. 解析原始日志为 .jsonl 格式
    echo "--> [2/3] 正在解析日志文件..."
    python3 "$PARSER_SCRIPT" \
        "${input_file}" \
        -o "${output_file}"
    if [ $? -ne 0 ]; then
        echo "日志解析失败: ${run_name}"
        continue
    fi
    echo "解析后的数据已保存到: ${output_file}"

    # 3. 从 .jsonl 文件绘制图表
    echo "--> [3/3] 正在生成图表..."
    python3 "$PLOTTER_SCRIPT" \
        "${output_file}" \
        "${figs_dir}" \
        --sma_window ${SMA_WINDOW} \
        --ema_span ${EMA_SPAN} \
        ${ANNOTATE_FLAG:-} # 如果ANNOTATE_FLAG未设置或为空，则此参数不会被添加
        ${HIDE_ORIGINAL_FLAG:-}
    if [ $? -ne 0 ]; then
        echo "图表生成失败: ${run_name}"
        continue
    fi
    echo "图表已保存到: ${figs_dir}"
    echo ""
done

echo "所有 Run 处理完毕。"