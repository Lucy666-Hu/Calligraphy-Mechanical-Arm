import pickle
import matplotlib.pyplot as plt
import matplotlib
import numpy as np

# 设置中文字体支持
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans', 'Arial Unicode MS']
matplotlib.rcParams['axes.unicode_minus'] = False

def visualize_chinese_strokes(word, strokes_data):
    """
    可视化汉字笔画轨迹
    Args:
        word: 汉字
        strokes_data: 笔画数据
    """
    if word not in strokes_data:
        print(f"找不到汉字 '{word}' 的数据")
        return
    
    strokes = strokes_data[word]
    
    # 创建图形
    fig, ax = plt.subplots(figsize=(12, 10))
    
    # 定义颜色列表，每个笔画用不同颜色
    colors = ['red', 'blue', 'green', 'orange', 'purple', 'brown', 'pink', 'gray', 'olive', 'cyan']
    
    print(f"汉字 '{word}' 共有 {len(strokes)} 个笔画：")
    
    for stroke_idx, stroke in enumerate(strokes):
        if not stroke:  # 跳过空笔画
            continue
            
        print(f"\n第 {stroke_idx + 1} 笔画，共 {len(stroke)} 个点：")
        
        # 提取当前笔画的x, y坐标
        x_coords = [point['x'] for point in stroke]
        y_coords = [point['y'] for point in stroke]
        
        # 打印坐标点
        for i, point in enumerate(stroke):
            print(f"  点 {i+1}: ({point['x']}, {point['y']})")
        
        # 选择颜色
        color = colors[stroke_idx % len(colors)]
        
        # 绘制笔画轨迹（连续线条）
        ax.plot(x_coords, y_coords, 
               color=color, 
               linewidth=3, 
               marker='o', 
               markersize=4,
               label=f'笔画 {stroke_idx + 1}')
        
        # 标记起点和终点
        if len(stroke) > 0:
            # 起点用绿色圆圈
            ax.plot(x_coords[0], y_coords[0], 
                   'go', markersize=8, 
                   markerfacecolor='lightgreen', 
                   markeredgecolor='darkgreen',
                   markeredgewidth=2)
            
            # 终点用红色方块
            ax.plot(x_coords[-1], y_coords[-1], 
                   'rs', markersize=8,
                   markerfacecolor='lightcoral',
                   markeredgecolor='darkred',
                   markeredgewidth=2)
        
        # 在笔画中间标注笔画序号
        if len(x_coords) > 0:
            mid_idx = len(x_coords) // 2
            ax.annotate(f'{stroke_idx + 1}', 
                       (x_coords[mid_idx], y_coords[mid_idx]),
                       xytext=(5, 5), textcoords='offset points',
                       fontsize=12, fontweight='bold',
                       bbox=dict(boxstyle='round,pad=0.3', 
                               facecolor='white', alpha=0.8))
    
    # 设置图形属性
    ax.set_xlabel('X 坐标', fontsize=12)
    ax.set_ylabel('Y 坐标', fontsize=12)
    ax.set_title(f'汉字 "{word}" 的笔画轨迹可视化', fontsize=16, fontweight='bold')
    ax.grid(True, alpha=0.3)
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    
    # 反转Y轴（因为图像坐标系Y轴向下）
    ax.invert_yaxis()
    
    # 设置相等的纵横比
    ax.set_aspect('equal')
    
    # 调整布局
    plt.tight_layout()
    
    # 添加说明文字
    legend_text = "说明：\n○ 绿色圆圈 = 笔画起点\n□ 红色方块 = 笔画终点\n数字 = 笔画顺序"
    ax.text(0.02, 0.98, legend_text, transform=ax.transAxes, 
           verticalalignment='top', fontsize=10,
           bbox=dict(boxstyle='round,pad=0.5', facecolor='lightyellow', alpha=0.8))
    
    plt.show()
    
    # 打印统计信息
    total_points = sum(len(stroke) for stroke in strokes)
    print(f"\n=== 统计信息 ===")
    print(f"汉字：{word}")
    print(f"总笔画数：{len(strokes)}")
    print(f"总点数：{total_points}")
    print(f"平均每笔画点数：{total_points/len(strokes):.1f}")

def analyze_coordinate_range(strokes):
    """分析坐标范围"""
    all_x = []
    all_y = []
    
    for stroke in strokes:
        for point in stroke:
            all_x.append(point['x'])
            all_y.append(point['y'])
    
    if all_x and all_y:
        print(f"\n=== 坐标范围分析 ===")
        print(f"X范围：{min(all_x):.1f} ~ {max(all_x):.1f} (宽度: {max(all_x) - min(all_x):.1f})")
        print(f"Y范围：{min(all_y):.1f} ~ {max(all_y):.1f} (高度: {max(all_y) - min(all_y):.1f})")
        print(f"中心点：({(min(all_x) + max(all_x))/2:.1f}, {(min(all_y) + max(all_y))/2:.1f})")

def main():
    # 输入文字
    word = input('想draw哪个汉字: ')
    
    try:
        # 读取数据
        with open('Chinese_strokes', 'rb') as f:
            data = pickle.load(f)
        
        if word in data:
            strokes = data[word]
            print(f"\n原始数据：")
            print(strokes)
            
            # 分析坐标范围
            analyze_coordinate_range(strokes)
            
            # 可视化显示
            visualize_chinese_strokes(word, data)
            
        else:
            print(f"找不到汉字 '{word}' 的数据")
            print("可用的汉字列表（前20个）：")
            available_chars = list(data.keys())[:20]
            print(available_chars)
            
    except FileNotFoundError:
        print("找不到 'Chinese_strokes' 文件")
    except Exception as e:
        print(f"读取数据时出错：{str(e)}")

if __name__ == "__main__":
    main()
