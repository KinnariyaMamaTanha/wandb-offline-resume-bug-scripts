import argparse
import json
import os
import matplotlib.pyplot as plt
from collections import defaultdict
import pandas as pd

def load_data(jsonl_file_path: str):
    """从jsonl文件中加载数据并将其组织成适合绘图的格式。"""
    metrics_data = defaultdict(list)
    print(f"正在从 {jsonl_file_path} 加载数据用于绘图...")
    with open(jsonl_file_path, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                data = json.loads(line)
                step = data.get('step')
                if step is None:
                    continue
                for key, value in data.items():
                    if key != 'step' and isinstance(value, (int, float)):
                        metrics_data[key].append((step, value))
            except json.JSONDecodeError:
                continue
    print(f"数据加载完成，共找到 {len(metrics_data)} 个度量。")
    return metrics_data

def plot_metrics(
    metrics_data: dict, 
    output_dir: str, 
    sma_window: int | None, 
    ema_span: float | None, 
    annotate: bool,
    hide_original: bool
):
    """为每个度量绘制图表，并将其保存到输出目录。"""
    print(f"开始生成图表，将保存到: {output_dir}")
    os.makedirs(output_dir, exist_ok=True)
    
    total_plots = len(metrics_data)
    
    for i, (key, points) in enumerate(metrics_data.items()):
        if not points:
            continue
            
        points.sort(key=lambda x: x[0])
        steps, values = zip(*points)
        df = pd.DataFrame({'steps': steps, 'values': values}).set_index('steps')

        plt.figure(figsize=(15, 8))
        
        # 根据条件决定是否绘制原始数据折线图
        show_original = not (hide_original and (sma_window or ema_span))
        
        if show_original:
            plt.plot(df.index, df['values'], marker='o', linestyle='-', markersize=4, alpha=0.7, label='Original')

        # 如果需要，绘制SMA平滑后的曲线
        if sma_window and sma_window > 1 and len(df) >= sma_window:
            sma_values = df['values'].rolling(window=sma_window, min_periods=1, center=True).mean()
            label = 'SMA' if not show_original and not ema_span else f'SMA (window={sma_window})'
            plt.plot(df.index, sma_values, linestyle='--', linewidth=2.5, label=label)

        # 如果需要，绘制EMA平滑后的曲线
        if ema_span and ema_span > 1 and len(df) > 1:
            ema_values = df['values'].ewm(span=ema_span, adjust=False).mean()
            label = 'EMA' if not show_original and not sma_window else f'EMA (span={ema_span})'
            plt.plot(df.index, ema_values, linestyle=':', linewidth=2.5, label=label)

        if annotate and show_original: # 标注通常只对原始数据有意义
            if len(df) > 50:
                print(f"警告: '{key}' 的数据点过多 ({len(df)} > 50)，跳过标注以防混乱。")
            else:
                for step, value in df['values'].items():
                    plt.annotate(f'{value:.3g}', (step, value), textcoords="offset points", xytext=(0, 10), ha='center', fontsize=8, arrowprops=dict(arrowstyle="->", connectionstyle="arc3,rad=.2"))

        plt.title(f'Metric: {key}', fontsize=16)
        plt.xlabel('Step', fontsize=12)
        plt.ylabel('Value', fontsize=12)
        plt.grid(True, which='both', linestyle='--', linewidth=0.5)
        plt.legend()
        plt.tight_layout()
        
        if '/' in key:
            path_parts = key.split('/')
            dir_path = os.path.join(output_dir, *path_parts[:-1])
            file_name = path_parts[-1]
        else:
            dir_path = output_dir
            file_name = key
        
        os.makedirs(dir_path, exist_ok=True)
        save_path = os.path.join(dir_path, f"{file_name}.png")
        plt.savefig(save_path, dpi=150)
        plt.close()
        
        print(f"({i+1}/{total_plots}) 已保存图表: {save_path}")

    print("\n所有图表已成功生成。")

def main():
    parser = argparse.ArgumentParser(
        description="从jsonl日志文件生成度量图表。",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
使用示例:
  python %(prog)s your_log_data.jsonl ./plots --sma_window 10
"""
    )
    parser.add_argument('jsonl_file', help='作为输入的jsonl文件路径。')
    parser.add_argument('output_dir', help='保存图表的文件夹路径。')
    parser.add_argument('--sma_window', type=int, help='用于SMA平滑的窗口大小。')
    parser.add_argument('--ema_span', type=float, help='用于EMA平滑的跨度(span)参数。')
    parser.add_argument('--annotate', action='store_true', help='在图表上标注数据点的值。')
    parser.add_argument(
        '--hide-original',
        action='store_true',
        help='当使用任何平滑方法时，隐藏原始数据曲线。'
    )
    
    args = parser.parse_args()
    
    if not os.path.exists(args.jsonl_file):
        print(f"错误: 输入文件未找到 {args.jsonl_file}")
        return

    metrics = load_data(args.jsonl_file)
    if metrics:
        plot_metrics(
            metrics, 
            args.output_dir, 
            args.sma_window, 
            args.ema_span, 
            args.annotate,
            args.hide_original
        )
    else:
        print("未找到可绘制的度量数据。")

if __name__ == "__main__":
    main() 