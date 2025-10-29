import pickle
import matplotlib.pyplot as plt
import matplotlib
import numpy as np
import threading
import DobotDllType as dType
import time
import os
import math
from matplotlib.animation import FuncAnimation

# 设置中文字体支持
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans', 'Arial Unicode MS']
matplotlib.rcParams['axes.unicode_minus'] = False

# 机械臂工作空间定义
WORKSPACE = {
    'x_min': 220,
    'x_max': 300, 
    'y_min': -60,
    'y_max': 60
}

# 全局变量
api = None
stop_event = threading.Event()
current_position = [0, 0]
HOME_POSITION_FILE = "./temp/home_position.npz"

def calibrate_home():
    """
    执行物理零点标定流程
    """
    input("请手动将机械臂移动到物理零点，按Enter继续...")
    current_pose = dType.GetPose(api)
    print(f"当前零点坐标：X:{current_pose[0]} Y:{current_pose[1]} Z:{current_pose[2]} R:{current_pose[3]}")
    
    # 设置HOME参数（X,Y,Z,R）
    home_params = [current_pose[0], current_pose[1], current_pose[2], current_pose[3]]
    dType.SetHOMEParams(api, *home_params, isQueued=1)
    
    return home_params

def manage_home_position():
    """
    管理零点位置：存在则加载，否则标定并保存
    """
    # 确保temp目录存在
    os.makedirs("./temp", exist_ok=True)
    
    if os.path.exists(HOME_POSITION_FILE):
        try:
            data = np.load(HOME_POSITION_FILE)
            home_params = data['home_params']
            print("\n检测到历史零点位置，正在加载...")
            print(f"X:{home_params[0]} Y:{home_params[1]} Z:{home_params[2]} R:{home_params[3]}")
            # 设置HOME参数
            dType.SetHOMEParams(api, *home_params, isQueued=1)
            dType.SetHOMECmd(api, temp=0, isQueued=1)
            time.sleep(20)
            print('归零操作已完成')
            return home_params
        except Exception as e:
            print(f"加载零点位置失败，需重新标定。错误：{str(e)}")
    
    # 执行零点标定流程
    home_params = calibrate_home()
    
    # 保存标定结果
    np.savez(HOME_POSITION_FILE, home_params=home_params)
    print(f"\n零点位置已保存至：{HOME_POSITION_FILE}")
    return home_params

def init_robot():
    """初始化机械臂连接"""
    global api
    CON_STR = {
        dType.DobotConnect.DobotConnect_NoError: "DobotConnect_NoError",
        dType.DobotConnect.DobotConnect_NotFound: "DobotConnect_NotFound",
        dType.DobotConnect.DobotConnect_Occupied: "DobotConnect_Occupied"}
    
    api = dType.load()
    state = dType.ConnectDobot(api, "", 115200)[0]
    print("Connect status:", CON_STR[state])
    
    if state != dType.DobotConnect.DobotConnect_NoError:
        raise ConnectionError("Failed to connect to Dobot")
    
    # 初始化参数
    dType.SetQueuedCmdClear(api)
    manage_home_position()
    dType.SetPTPJointParams(api, 200, 200, 200, 200, 200, 200, 200, 200, isQueued=1)
    dType.SetPTPCommonParams(api, 100, 100, isQueued=1)
    dType.SetEndEffectorSuctionCup(api, 1, 0, 1)
    time.sleep(2)
    dType.SetQueuedCmdStartExec(api)
    return api

def safe_disconnect():
    """安全断开连接"""
    global api
    if api:
        print("正在安全断开连接...")
        dType.SetQueuedCmdStopExec(api)
        time.sleep(1)
        dType.DisconnectDobot(api)
        api = None
        print("机械臂已断开连接")

def flip_y_coordinate(x, y, bounds):
    """上下翻转坐标"""
    x_min, x_max, y_min, y_max = bounds
    center_y = (y_min + y_max) / 2
    flipped_y = 2 * center_y - y
    return x, flipped_y

def map_to_workspace(x, y, bounds):
    """将坐标映射到机械臂工作空间（包含上下翻转）"""
    # 先进行上下翻转
    flipped_x, flipped_y = flip_y_coordinate(x, y, bounds)
    
    x_min, x_max, y_min, y_max = bounds
    
    # 计算内容尺寸
    content_width = x_max - x_min
    content_height = y_max - y_min
    
    # 防止除零错误
    if content_width == 0:
        content_width = 1
    if content_height == 0:
        content_height = 1
    
    # 工作空间参数（留出安全边距）
    margin = 5
    X_MIN = WORKSPACE['x_min'] + margin
    X_MAX = WORKSPACE['x_max'] - margin
    Y_MIN = WORKSPACE['y_min'] + margin
    Y_MAX = WORKSPACE['y_max'] - margin
    
    # 计算可用空间
    available_width = X_MAX - X_MIN
    available_height = Y_MAX - Y_MIN
    
    # 计算缩放比例(保持纵横比)
    x_scale = available_width / content_width
    y_scale = available_height / content_height
    scale = min(x_scale, y_scale) * 1.3
    
    # 缩放并平移到工作空间中心
    scaled_width = content_width * scale
    scaled_height = content_height * scale
    
    # 计算居中偏移
    offset_x = (available_width - scaled_width) / 2
    offset_y = (available_height - scaled_height) / 2
    
    # 映射坐标（使用翻转后的坐标）
    mapped_x = X_MIN + (flipped_x - x_min) * scale + offset_x
    mapped_y = Y_MIN + (flipped_y - y_min) * scale + offset_y
    
    return mapped_x, mapped_y, scale

def generate_chinese_trajectory(word, strokes_data):
    """生成汉字书写轨迹"""
    if word not in strokes_data:
        print(f"找不到汉字 '{word}' 的数据")
        return None, None
    
    strokes = strokes_data[word]
    
    # 收集所有坐标点，计算边界
    all_x = []
    all_y = []
    for stroke in strokes:
        for point in stroke:
            all_x.append(point['x'])
            all_y.append(point['y'])
    
    if not all_x or not all_y:
        print("没有有效的坐标数据")
        return None, None
    
    # 计算原始边界
    original_bounds = (min(all_x), max(all_x), min(all_y), max(all_y))
    
    print(f"\n=== 汉字 '{word}' 轨迹生成 ===")
    print(f"原始坐标范围：X[{original_bounds[0]:.1f}, {original_bounds[1]:.1f}], Y[{original_bounds[2]:.1f}, {original_bounds[3]:.1f}]")
    
    # 存储映射后的轨迹数据
    trajectory = []
    
    for stroke_idx, stroke in enumerate(strokes):
        if not stroke:  # 跳过空笔画
            continue
            
        print(f"第 {stroke_idx + 1} 笔画，共 {len(stroke)} 个点")
        
        for i, point in enumerate(stroke):
            # 映射坐标（包含上下翻转）
            mapped_x, mapped_y, scale = map_to_workspace(point['x'], point['y'], original_bounds)
            
            # 存储到轨迹数据
            if i == 0:
                # 抬笔移动到起点
                trajectory.append({
                    'x': mapped_x, 'y': mapped_y, 'z': 70, 'pen': 0, 'stroke': stroke_idx + 1
                })
                # 落笔
                trajectory.append({
                    'x': mapped_x, 'y': mapped_y, 'z': 50, 'pen': 1, 'stroke': stroke_idx + 1
                })
            else:
                # 书写移动
                trajectory.append({
                    'x': mapped_x, 'y': mapped_y, 'z': 50, 'pen': 1, 'stroke': stroke_idx + 1
                })
        
        # 笔画结束抬笔
        if stroke:
            last_point = stroke[-1]
            mapped_x, mapped_y, _ = map_to_workspace(last_point['x'], last_point['y'], original_bounds)
            trajectory.append({
                'x': mapped_x, 'y': mapped_y, 'z': 70, 'pen': 0, 'stroke': stroke_idx + 1
            })
    
    print(f"生成轨迹点数：{len(trajectory)}")
    return trajectory, original_bounds

def chinese_writing_thread(trajectory, safe_height=40, draw_height=20):
    """汉字书写控制线程"""
    global current_position
    try:
        print("开始汉字书写...")
        
        current_stroke = -1
        
        for i, point in enumerate(trajectory):
            if stop_event.is_set():
                break
            
            x, y, z = point['x'], point['y'], point['z']
            pen_state = point['pen']
            stroke_num = point['stroke']
            
            # 检查是否开始新笔画
            if stroke_num != current_stroke:
                current_stroke = stroke_num
                print(f"开始第 {stroke_num} 笔画")
            
            # 根据笔画状态设置速度
            if pen_state == 0:  # 抬笔状态
                speed = 2000  # 快速移动
                print(f"  抬笔移动到: ({x:.2f}, {y:.2f}, {z})")
            else:  # 落笔状态
                speed = 300   # 慢速书写
                print(f"  书写移动到: ({x:.2f}, {y:.2f}, {z})")
            
            # 执行移动
            dType.SetPTPCmd(api, 2, x, y, z, 0, isQueued=1)
            
            # 根据状态调整等待时间
            if pen_state == 0:
                time.sleep(0.5)  # 抬笔移动等待时间
            else:
                time.sleep(0.1)  # 书写移动等待时间
            
            # 更新当前位置
            current_position = [x, y]
        
        print("汉字书写完成！")
        
    except Exception as e:
        print(f"书写控制线程错误: {str(e)}")
    finally:
        if not stop_event.is_set() and trajectory:
            print("确保最后抬笔到安全高度...")
            last_point = trajectory[-1]
            # 强制抬笔到安全高度，无论最后一点的状态如何
            dType.SetPTPCmd(api, 2, last_point['x'], last_point['y'], 70, 0, isQueued=1)
            time.sleep(1)
            print("最后抬笔完成")

def realtime_display_chinese(trajectory, word):
    """实时显示汉字书写过程"""
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # 提取所有书写点（pen=1的点）
    writing_points = [(p['x'], p['y']) for p in trajectory if p['pen'] == 1]
    if not writing_points:
        print("没有书写点可显示")
        return
    
    writing_points = np.array(writing_points)
    
    # 设置显示范围
    x_margin = 10
    y_margin = 10
    ax.set_xlim(writing_points[:, 0].min() - x_margin, writing_points[:, 0].max() + x_margin)
    ax.set_ylim(writing_points[:, 1].min() - y_margin, writing_points[:, 1].max() + y_margin)
    
    # 绘制工作空间边界
    workspace_x = [WORKSPACE['x_min'], WORKSPACE['x_max'], WORKSPACE['x_max'], WORKSPACE['x_min'], WORKSPACE['x_min']]
    workspace_y = [WORKSPACE['y_min'], WORKSPACE['y_min'], WORKSPACE['y_max'], WORKSPACE['y_max'], WORKSPACE['y_min']]
    ax.plot(workspace_x, workspace_y, 'r--', alpha=0.5, linewidth=1, label='工作空间')
    
    # 初始化绘图元素
    written_line, = ax.plot([], [], 'b-', linewidth=2, label='已书写')
    current_pos, = ax.plot([], [], 'ro', markersize=8, label='当前位置')
    
    ax.set_xlabel('X 坐标 (mm)')
    ax.set_ylabel('Y 坐标 (mm)')
    ax.set_title(f'汉字 "{word}" 实时书写过程')
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.set_aspect('equal')
    
    # 记录已绘制的轨迹
    drawn_trajectory = []
    
    def update(frame):
        if stop_event.is_set():
            return written_line, current_pos
        
        # 获取当前位置
        curr_x, curr_y = current_position
        
        # 检查是否有新的书写点
        for point in trajectory:
            if (point['pen'] == 1 and 
                abs(point['x'] - curr_x) < 2 and abs(point['y'] - curr_y) < 2 and
                [point['x'], point['y']] not in drawn_trajectory):
                drawn_trajectory.append([point['x'], point['y']])
        
        # 更新显示
        if drawn_trajectory:
            traj_array = np.array(drawn_trajectory)
            written_line.set_data(traj_array[:, 0], traj_array[:, 1])
        
        current_pos.set_data([curr_x], [curr_y])
        
        return written_line, current_pos
    
    ani = FuncAnimation(fig, update, frames=200, interval=200, blit=True)
    plt.show()

def preview_chinese_trajectory(trajectory, word, original_bounds):
    """预览汉字书写轨迹"""
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # 按笔画分组显示
    strokes = {}
    for point in trajectory:
        stroke_num = point['stroke']
        if stroke_num not in strokes:
            strokes[stroke_num] = {'x': [], 'y': []}
        if point['pen'] == 1:  # 只显示书写点
            strokes[stroke_num]['x'].append(point['x'])
            strokes[stroke_num]['y'].append(point['y'])
    
    # 绘制每个笔画
    colors = ['red', 'blue', 'green', 'orange', 'purple', 'brown', 'pink', 'gray', 'olive', 'cyan']
    for i, (stroke_num, stroke_data) in enumerate(strokes.items()):
        if stroke_data['x']:  # 确保有数据
            color = colors[i % len(colors)]
            ax.plot(stroke_data['x'], stroke_data['y'], 
                   color=color, linewidth=3, marker='o', markersize=3,
                   label=f'笔画 {stroke_num}')
    
    # 绘制工作空间边界
    workspace_x = [WORKSPACE['x_min'], WORKSPACE['x_max'], WORKSPACE['x_max'], WORKSPACE['x_min'], WORKSPACE['x_min']]
    workspace_y = [WORKSPACE['y_min'], WORKSPACE['y_min'], WORKSPACE['y_max'], WORKSPACE['y_max'], WORKSPACE['y_min']]
    ax.plot(workspace_x, workspace_y, 'r--', alpha=0.7, linewidth=2, label='工作空间边界')
    
    ax.set_xlabel('X 坐标 (mm)')
    ax.set_ylabel('Y 坐标 (mm)')
    ax.set_title(f'汉字 "{word}" 书写轨迹预览')
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.set_aspect('equal')
    
    # 设置显示范围
    margin = 20
    ax.set_xlim(WORKSPACE['x_min'] - margin, WORKSPACE['x_max'] + margin)
    ax.set_ylim(WORKSPACE['y_min'] - margin, WORKSPACE['y_max'] + margin)
    
    plt.show()

def main():
    global api
    
    try:
        # 读取汉字数据（只读一次）
        try:
            with open('Chinese_strokes', 'rb') as f:
                data = pickle.load(f)
        except FileNotFoundError:
            print("找不到 'Chinese_strokes' 文件")
            return
        
        # 初始化机械臂（只初始化一次）
        print("正在初始化机械臂...")
        api = init_robot()
        
        # 连续书写循环
        while True:
            # 输入汉字
            word = input('\n想要书写哪个汉字（输入c结束）: ').strip()
            
            # 检查是否结束
            if word.lower() == 'c':
                print("结束书写程序")
                break
            
            if not word:
                print("请输入有效的汉字")
                continue
            
            if word not in data:
                print(f"找不到汉字 '{word}' 的数据")
                print("可用的汉字列表（前20个）：")
                available_chars = list(data.keys())[:20]
                print(available_chars)
                continue
            
            # 生成汉字书写轨迹
            trajectory, original_bounds = generate_chinese_trajectory(word, data)
            if not trajectory:
                continue
            
            # 预览轨迹
            print("正在显示轨迹预览...")
            preview_chinese_trajectory(trajectory, word, original_bounds)
            
            # 询问是否开始书写
            start_writing = input("是否开始机械臂书写？(y/n): ").strip().lower()
            if start_writing != 'y':
                print("跳过当前汉字")
                continue
            
            # 重置停止事件
            stop_event.clear()
            
            # 启动书写线程
            writing_thread = threading.Thread(
                target=chinese_writing_thread,
                args=(trajectory, 40, 20)
            )
            writing_thread.start()
            
            # 启动实时显示
            realtime_display_chinese(trajectory, word)
            
            # 等待书写完成
            writing_thread.join()
            
            print(f"汉字 '{word}' 书写完成！")
        
    except KeyboardInterrupt:
        print("用户中断，停止书写...")
        stop_event.set()
    except Exception as e:
        print(f"程序错误: {str(e)}")
    finally:
        safe_disconnect()


if __name__ == "__main__":
    main()
