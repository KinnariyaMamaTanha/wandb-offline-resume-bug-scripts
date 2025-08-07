import argparse
import json
import os
import matplotlib.pyplot as plt
from collections import defaultdict
import pandas as pd

def load_all_experiments(inputs: list[tuple[str, str]]):
    """
    从多个实验文件中加载数据。
    
    Args:
        inputs: 一个元组列表，每个元组是 (file_path, experiment_name)。
    
    Returns:
        一个字典，将实验名称映射到其度量数据，以及所有度量键的列表。
        {'exp_name': {'metric_key': [(step, value), ...], ...}}, [metric_key1, ...]
    """
    experiments_data = {}
    all_metric_keys = set()
    
    print("开始加载所有实验数据...")
    for file_path, exp_name in inputs:
        if not os.path.exists(file_path):
            print(f"警告: 输入文件未找到，已跳过: {file_path}")
            continue
            
        print(f"  - 正在加载实验 '{exp_name}' 从: {file_path}")
        metrics_data = defaultdict(list)
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        data = json.loads(line)
                        step = data.get('step')
                        if step is None:
                            continue
                        for key, value in data.items():
                            if key != 'step' and isinstance(value, (int, float)):
                                metrics_data[key].append((step, value))
                                all_metric_keys.add(key)
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            print(f"读取文件 {file_path} 时发生错误: {e}")
            continue
        
        # 为每个度量按step排序
        for key in metrics_data:
            metrics_data[key].sort(key=lambda x: x[0])
            
        experiments_data[exp_name] = metrics_data

    print(f"数据加载完成。共 {len(experiments_data)} 个实验, {len(all_metric_keys)} 个独立度量。")
    return experiments_data, sorted(list(all_metric_keys))

def plot_comparison(
    experiments_data: dict, 
    all_metric_keys: list,
    output_dir: str, 
    sma_window: int | None, 
    ema_span: float | None, 
    annotate: bool,
    hide_original: bool
):
    """
    对于每个度量，用每个实验的曲线绘制一个对比图。
    """
    print(f"开始生成对比图表，将保存到: {output_dir}")
    os.makedirs(output_dir, exist_ok=True)
    
    total_plots = len(all_metric_keys)
    
    for i, metric_key in enumerate(all_metric_keys):
        plt.figure(figsize=(15, 8))
        plt.title(f'Comparison for Metric: {metric_key}', fontsize=16)
        plt.xlabel('Step', fontsize=12)
        plt.ylabel('Value', fontsize=12)
        plt.grid(True, which='both', linestyle='--', linewidth=0.5)

        has_data = False
        for exp_name, metrics_data in experiments_data.items():
            if metric_key in metrics_data and metrics_data[metric_key]:
                has_data = True
                points = metrics_data[metric_key]
                steps, values = zip(*points)
                df = pd.DataFrame({'steps': steps, 'values': values}).set_index('steps')
                
                show_original = not (hide_original and (sma_window or ema_span))

                # 绘制原始数据
                if show_original:
                    plt.plot(df.index, df['values'], marker='.', linestyle='-', markersize=5, alpha=0.7, label=f'{exp_name}')
                
                # 绘制SMA平滑曲线
                if sma_window and sma_window > 1 and len(df) >= sma_window:
                    sma_values = df['values'].rolling(window=sma_window, min_periods=1, center=True).mean()
                    label = f'{exp_name} (SMA)' if show_original else exp_name
                    plt.plot(df.index, sma_values, linestyle='--', linewidth=2.5, label=label)

                # 绘制EMA平滑曲线
                if ema_span and ema_span > 1 and len(df) > 1:
                    ema_values = df['values'].ewm(span=ema_span, adjust=False).mean()
                    label = f'{exp_name} (EMA)' if show_original else exp_name
                    plt.plot(df.index, ema_values, linestyle=':', linewidth=2.5, label=label)
                
                # 标注数据点 (请谨慎使用)
                if annotate and show_original:
                    # 对比图的标注阈值更严格
                    if len(df) > 25: 
                        print(f"警告: '{metric_key}' for '{exp_name}' 的数据点过多 ({len(df)} > 25)，跳过标注以防混乱。")
                    else:
                        for step, value in df['values'].items():
                            plt.annotate(f'{value:.3g}', (step, value), textcoords="offset points", xytext=(0, 10), ha='center', fontsize=7)

        if not has_data:
            plt.close()
            continue

        plt.legend()
        plt.tight_layout()
        
        # 决定输出路径
        if '/' in metric_key:
            path_parts = metric_key.split('/')
            dir_path = os.path.join(output_dir, *path_parts[:-1])
            file_name = path_parts[-1]
        else:
            dir_path = output_dir
            file_name = metric_key
        
        os.makedirs(dir_path, exist_ok=True)
        save_path = os.path.join(dir_path, f"{file_name}.png")
        plt.savefig(save_path, dpi=150)
        plt.close()
        
        print(f"({i+1}/{total_plots}) 已保存对比图表: {save_path}")

    print("\n所有对比图表已成功生成。")

def main():
    parser = argparse.ArgumentParser(
        description="将多个不同实验的 metrics.jsonl 文件中的曲线绘制在同一张图上进行对比。",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
使用示例:
  python %(prog)s \\
    --input ./exp/lw/run1/metrics.jsonl "Llama2-7B" \\
    --input ./exp/grpo/run2/metrics.jsonl "Mistral-7B" \\
    -o ./comparison_plots --sma_window 10

此脚本会为每个共同的度量（metric）生成一张图表。
每张图表上会包含来自 'Llama2-7B' 和 'Mistral-7B' 两个实验的曲线。
图表将保存在 `./comparison_plots` 目录下。
"""
    )
    parser.add_argument(
        '--input', 
        action='append', 
        nargs=2, 
        metavar=('PATH', 'NAME'), 
        required=True,
        help='输入一个 metrics.jsonl 文件路径和一个用于图例的实验名称。可多次使用此参数。'
    )
    parser.add_argument('-o', '--output_dir', required=True, help='保存对比图表的文件夹路径。')
    parser.add_argument('--sma_window', type=int, help='用于SMA平滑的窗口大小。')
    parser.add_argument('--ema_span', type=float, help='用于EMA平滑的跨度(span)参数。')
    parser.add_argument('--annotate', action='store_true', help='在图表上标注数据点的值 (请谨慎使用)。')
    parser.add_argument(
        '--hide-original',
        action='store_true',
        help='当使用任何平滑方法时，隐藏原始数据曲线。'
    )
    
    args = parser.parse_args()

    experiments_data, all_metric_keys = load_all_experiments(args.input)
    
    if experiments_data:
        plot_comparison(
            experiments_data, 
            all_metric_keys,
            args.output_dir, 
            args.sma_window, 
            args.ema_span, 
            args.annotate,
            args.hide_original
        )
    else:
        print("未能从任何输入文件中加载数据。")

if __name__ == "__main__":
    main()
