# -*- coding: utf-8 -*-
# @Time    : 2018/1/9 10:43
# @Author  : play4fun
# @File    : uArm_draw_多个汉字.py
# @Software: PyCharm

"""
uArm机械臂写汉字程序
功能：控制uArm机械臂根据预先存储的汉字笔画数据来书写汉字
"""

import pickle
from time import sleep

# ========================= 配置参数 =========================
# 设置要书写的句子
sentense = '新年快乐'  # 要书写的汉字内容
# sentense = '万二三丁'  # 备选内容

num = len(sentense)  # 计算汉字数量
width = 70  # 每个汉字的宽度间距（毫米）

# ========================= 加载汉字笔画数据 =========================
# 从pickle文件中读取汉字笔画坐标数据
with open('Chinese_strokes', 'rb') as f:
    data = pickle.load(f)  # data格式：{汉字: [笔画1, 笔画2, ...]}


# ========================= 初始化机械臂 =========================
# from uf.wrapper.swift_api import SwiftAPI
# from uf.utils.log import *

# 设置日志级别
# logger_init(logging.VERBOSE)
print('setup swift ...')
# swift = SwiftAPI()  # 创建机械臂API对象
print('sleep 2 sec ...')
sleep(2)  # 等待机械臂初始化

# ========================= 设置书写中心点 =========================
# 注意：由于swift.get_position()返回位置不准确，手动设置中心点
pos = [229, 0, 10]  # 手动设置的中心坐标 [x, y, z]
pen_tip_height = pos[2]  # 笔尖接触桌面的高度
center = {'x': pos[0], 'y': pos[1], 'z': pen_tip_height + 20}  # 书写中心点

# 将机械臂移动到起始位置（抬高40mm）
# swift.set_position(x=center['x'], y=center['y'], z=pen_tip_height + 40, wait=True)

# ========================= 开始书写汉字 =========================
for i, word in enumerate(sentense):
    # 计算每个汉字的书写位置
    x_pos = 0 + center['x']  # x坐标固定在中心
    y_pos = width * (i - num / 2 + 1) + center['y']  # y坐标根据汉字顺序计算
    
    print('----------正在书写:', word)
    strokes = data[word]  # 获取当前汉字的所有笔画数据
    print(strokes)
    # 遍历每一笔画
    for st in strokes:
        print('--开始新笔画')
        
        # 遍历笔画中的每个点
        for po in st:
            print('坐标点:', po['x'], po['y'])
            
            # 坐标转换：将笔画数据坐标转换为机械臂坐标
            # 注意：这里进行了坐标轴的旋转映射
            x = x_pos + po['y'] / 10  # y坐标映射到x轴
            y = y_pos + po['x'] / 10 - width  # x坐标映射到y轴
            
            # 机械臂运动：先移动到目标位置
            # swift.set_position(x=x, y=y, wait=True)
            # 再下降笔尖到书写高度
            # swift.set_position(z=pen_tip_height - 1, wait=True)
            sleep(0.5)  # 停顿确保书写
        
        # 完成一笔画后，抬起笔尖
        # swift.set_position(z=pen_tip_height + 20, wait=True)
        sleep(0.5)
    
    sleep(0.5)  # 完成一个汉字后的停顿

# ========================= 书写完成，复位 =========================
sleep(3)
print('重置机械臂')
# swift.set_buzzer()  # 蜂鸣器提示
# swift.reset(x=103, y=0, z=42, speed=1000)  # 机械臂复位到初始位置
