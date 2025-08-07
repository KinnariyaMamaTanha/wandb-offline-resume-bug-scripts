import argparse
import json
import os

def merge_jsonl_files(input_files: list, output_file_path: str):
    """
    合并多个 metrics.jsonl 文件，根据 'step' 键去重并排序。
    后出现的文件中的数据会覆盖先出现的文件中相同 'step' 的数据。
    """
    merged_data = {}
    print("开始合并 metrics.jsonl 文件...")
    
    for file_path in input_files:
        if not os.path.exists(file_path):
            print(f"警告: 输入文件未找到，已跳过: {file_path}")
            continue
            
        print(f"  - 正在读取: {file_path}")
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        data = json.loads(line)
                        if 'step' in data:
                            # 如果step已存在，后来的数据会覆盖之前的数据
                            merged_data[data['step']] = data
                        else:
                            print(f"警告: 在 {file_path} 中跳过缺少 'step' 的行: {line.strip()}")
                    except json.JSONDecodeError:
                        print(f"警告: 在 {file_path} 中跳过无效的JSON行: {line.strip()}")
        except Exception as e:
            print(f"读取文件 {file_path} 时发生错误: {e}")
            
    if not merged_data:
        print("错误: 未能从任何文件中加载有效数据。无法创建合并文件。")
        return False

    # 按 'step' 键对数据进行排序
    sorted_data = sorted(merged_data.values(), key=lambda x: x['step'])
    
    # 获取输出文件所在的目录，并确保它存在
    output_dir = os.path.dirname(output_file_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    
    # 将排序后的数据写入新的 jsonl 文件
    try:
        with open(output_file_path, 'w', encoding='utf-8') as f:
            for item in sorted_data:
                f.write(json.dumps(item, ensure_ascii=False) + '\n')
    except Exception as e:
        print(f"写入到输出文件 {output_file_path} 时发生错误: {e}")
        return False
            
    print(f"\n合并完成。共 {len(sorted_data)} 条独立数据点已保存至: {output_file_path}")
    return True

def main():
    parser = argparse.ArgumentParser(
        description="合并多个 metrics.jsonl 文件，根据 'step' 键去重并排序。",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
使用示例:
  python %(prog)s \\
    ./run1/metrics.jsonl \\
    ./run2/metrics.jsonl \\
    -o ./merged_run/merged_metrics.jsonl

此脚本会将 run1 和 run2 的 metrics.jsonl 文件合并，
将去重并排序后的数据保存到指定的输出文件中。
"""
    )
    parser.add_argument('input_files', nargs='+', help='一个或多个需要合并的 metrics.jsonl 文件路径。')
    parser.add_argument('-o', '--output_file', required=True, help='合并后的输出文件路径 (例如: ./merged/metrics.jsonl)。')
    
    args = parser.parse_args()
    
    merge_jsonl_files(args.input_files, args.output_file)

if __name__ == "__main__":
    main() 