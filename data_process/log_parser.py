import argparse
import json
import re

def parse_line(line: str):
    """
    从单行日志中解析出键值对。
    期望的格式是包含 'line: "..."' 的字符串，并且引号内必须包含 'step:' 和 'training/epoch' 键。
    """
    match = re.search(r'line: "(.*)"', line)
    if not match:
        return None

    content = match.group(1).strip()
    data = {}
    
    # 通过空白符分割，并处理每个部分
    parts = re.split(r'\s+', content)
    for part in parts:
        if ':' in part:
            # 从右边分割一次，以防键名中也包含冒号
            key, value_str = part.rsplit(':', 1)
            try:
                # 尝试将值转换为数值类型
                if '.' in value_str:
                    value = float(value_str)
                else:
                    value = int(value_str)
            except (ValueError, TypeError):
                value = value_str
            data[key.strip()] = value
            
    # 确保 "step" 和 "training/epoch" 是必要键
    if "step" not in data or "training/epoch" not in data:
        return None
            
    return data

def process_files(input_files: list, output_file: str):
    """
    处理输入文件列表，并将解析后的数据写入输出的jsonl文件。
    """
    total_lines_processed = 0
    print(f"开始处理文件，将输出到 {output_file}")
    with open(output_file, 'w', encoding='utf-8') as out_f:
        for file_path in input_files:
            print(f"正在处理 {file_path}...")
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as in_f:
                    for line in in_f:
                        # 检查 line: ", "step:", 和 "training/epoch:" 是否都在行内可以作为一种优化，避免不必要的解析
                        if 'line: "' in line and 'step:' in line and 'training/epoch:' in line:
                            parsed_data = parse_line(line)
                            if parsed_data:
                                out_f.write(json.dumps(parsed_data, ensure_ascii=False) + '\n')
                                total_lines_processed += 1
            except FileNotFoundError:
                print(f"警告: 文件未找到 {file_path}")
            except Exception as e:
                print(f"处理文件 {file_path} 时发生错误: {e}")
    
    print(f"\n处理完成。共找到并处理了 {total_lines_processed} 条匹配的日志。")
    print(f"数据已保存到 {output_file}")

def main():
    parser = argparse.ArgumentParser(
        description='从日志文件中解析键值对数据并存为jsonl文件。',
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
使用示例:
  python %(prog)s file1.log file2.log --output_file output.jsonl

此脚本会读取 `file1.log` 和 `file2.log` 文件, 查找包含 `line: "..."` 
且引号内必须含有 `step:` 和 `training/epoch:` 键的行, 解析其中的键值对, 
并将它们作为JSON对象写入 `output.jsonl` 文件。
"""
    )
    parser.add_argument('input_files', nargs='+', help='一个或多个输入日志文件的路径。')
    parser.add_argument('-o', '--output_file', required=True, help='输出的jsonl文件路径。')
    
    args = parser.parse_args()
    
    process_files(args.input_files, args.output_file)

if __name__ == "__main__":
    main() 