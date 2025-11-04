# !/usr/bin/env python
# -*- coding:utf-8 -*-

"""
@file: ball_game.py
@author: wz
@time: 2024/4/22 15:59
"""
import pygame
import random
import time
import os
import sys
import logging

# 配置日志记录
logging.basicConfig(
    filename=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'error.log'),
    level=logging.ERROR,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# 初始化pygame
pygame.init()
# 单独初始化混音器
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
# 初始化字体模块
pygame.font.init()

try:
    # 尝试全屏模式，启用垂直同步和硬件加速
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN | pygame.DOUBLEBUF | pygame.HWSURFACE)
    pygame.display.set_caption("全屏小球点击游戏")
except pygame.error as e:
    error_msg = f"全屏模式失败，错误信息: {e}"
    print(error_msg)
    logging.error(error_msg)
    print("切换到窗口模式")
    try:
        screen = pygame.display.set_mode((800, 600), pygame.DOUBLEBUF | pygame.HWSURFACE)
        pygame.display.set_caption("窗口模式小球点击游戏")
    except pygame.error as e2:
        error_msg2 = f"窗口模式失败，错误信息: {e2}"
        print(error_msg2)
        logging.error(error_msg2)
        pygame.quit()
        sys.exit(1)

# 获取实际的屏幕尺寸
WIDTH, HEIGHT = screen.get_size()

# 预加载音效
click_sound = None
try:
    click_sound = pygame.mixer.Sound('click_sound.wav')
except pygame.error as e:
    error_msg = f"音效文件加载失败，请检查文件是否存在。错误信息: {e}"
    print(error_msg)
    logging.error(error_msg)

# 预加载背景音乐
background_music_loaded = False
try:
    music_file = 'Lastone.WAV'
    absolute_music_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), music_file)
    if os.path.isfile(absolute_music_path):
        pygame.mixer.music.load(absolute_music_path)
        pygame.mixer.music.set_volume(0.5)
        background_music_loaded = True
        print(f"背景音乐文件{absolute_music_path}加载成功")
    else:
        error_msg = f"背景音乐文件 {absolute_music_path} 不存在，请检查文件路径。"
        print(error_msg)
        logging.error(error_msg)
except pygame.error as e:
    error_msg = f"背景音乐加载失败，错误信息: {e}，请检查文件格式和权限。"
    print(error_msg)
    logging.error(error_msg)
except Exception as e:
    error_msg = f"加载背景音乐时发生未知错误: {e}"
    print(error_msg)
    logging.error(error_msg)

# 字体缓存
global_font_cache = {}

# 跨平台字体加载
def get_font(size=24):
    cache_key = f"normal_{size}"
    if cache_key in global_font_cache:
        return global_font_cache[cache_key]
    
    if sys.platform == "win32":
        font_paths = [
            "C:/Windows/Fonts/simhei.ttf",  # Windows 黑体
            "C:/Windows/Fonts/arial.ttf"   # Windows Arial
        ]
    elif sys.platform == "darwin":  # macOS
        font_paths = [
            "/Library/Fonts/Arial.ttf",
            "/System/Library/Fonts/Supplemental/Songti.ttc"  # 宋体
        ]
    else:  # Linux
        font_paths = [
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttf"  # 文泉驿正黑
        ]

    for path in font_paths:
        try:
            font = pygame.font.Font(path, size)
            global_font_cache[cache_key] = font
            return font
        except FileNotFoundError:
            continue
    
    font = pygame.font.Font(None, size)
    global_font_cache[cache_key] = font
    return font

# 更完善的获取支持中文的字体函数
def get_chinese_font(size=36):
    cache_key = f"chinese_{size}"
    if cache_key in global_font_cache:
        return global_font_cache[cache_key]
    
    if sys.platform == "win32":
        font_paths = [
            "C:/Windows/Fonts/simhei.ttf",  # 黑体
            "C:/Windows/Fonts/simsun.ttc",  # 宋体
            "C:/Windows/Fonts/msyh.ttc"  # 微软雅黑
        ]
    elif sys.platform == "darwin":  # macOS
        font_paths = [
            "/System/Library/Fonts/Supplemental/Songti.ttc",  # 宋体
            "/System/Library/Fonts/Supplemental/STHeiti Light.ttc",  # 黑体
            "/System/Library/Fonts/STHeiti Medium.ttc"
        ]
    else:  # Linux
        font_paths = [
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttf",  # 文泉驿正黑
            "/usr/share/fonts/truetype/arphic/ukai.ttf",  # 文鼎宋体
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"
        ]

    for path in font_paths:
        try:
            font = pygame.font.Font(path, size)
            global_font_cache[cache_key] = font
            return font
        except FileNotFoundError:
            continue
    except pygame.error as e:
        error_msg = f"加载字体 {path} 时出错: {e}"
        print(error_msg)
        logging.error(error_msg)
        continue
    
    print("未找到合适的字体，使用默认字体")
    font = pygame.font.Font(None, size)
    global_font_cache[cache_key] = font
    return font

# 初始化字体
font = get_font()
author_font = get_chinese_font()

# 定义球类
class Ball:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.visible = True
        self.last_disappear_time = 0

    def draw(self, screen):
        if self.visible:
            pygame.draw.circle(screen, self.color, (self.x, self.y), self.radius)

    def is_clicked(self, mouse_pos):
        if self.visible:
            distance = ((mouse_pos[0] - self.x) ** 2 + (mouse_pos[1] - self.y) ** 2) ** 0.5
            return distance <= self.radius
        return False

# 首页设置
def show_start_page():
    global background_music_loaded
    
    # 播放背景音乐（如果已加载）
    if background_music_loaded and not pygame.mixer.music.get_busy():
        try:
            pygame.mixer.music.play(-1)
            print("背景音乐开始播放")
        except pygame.error as e:
            error_msg = f"播放背景音乐失败: {e}"
            print(error_msg)
            logging.error(error_msg)

    input_boxes = []
    labels = ["小球半径", "小球数量", "小球重生时间(秒)", "练习个数"]
    values = ["", "", "", ""]
    start_button = pygame.Rect(WIDTH // 2 - 100, HEIGHT - 100, 200, 50)
    # 添加退出按钮
    exit_button = pygame.Rect(20, HEIGHT - 70, 100, 50)
    active = None
    label_input_gap = 20
    # 将内容置于页面中部
    start_y = HEIGHT // 2 - (len(labels) * 60) // 2  

    # 使用全局预加载的字体
    global author_font

    # 预加载背景图片
    global background_image, background_image_pos
    
    if 'background_image' not in globals():
        try:
            # 加载背景图片，这里假设图片名为 bg.jpg，你可以替换为实际文件名
            background_image = pygame.image.load('bg.jpg')
            # 定义缩小比例，你可以根据需要调整这个值
            scale_factor = 0.23   
            new_width = int(background_image.get_width() * scale_factor)
            new_height = int(background_image.get_height() * scale_factor)
            # 调整图片大小
            background_image = pygame.transform.scale(background_image, (new_width, new_height))
            # 计算图片居中显示的位置
            background_image_pos = ((WIDTH - new_width) // 2, (HEIGHT - new_height) // 2)
            print("背景图片加载成功")
        except pygame.error as e:
            error_msg = f"背景图片加载失败，请检查文件是否存在。错误信息: {e}"
            print(error_msg)
            logging.error(error_msg)
            background_image = None
            background_image_pos = (0, 0)

    running = True
    while running:
        screen.fill((0, 0, 0))
        if background_image:
            # 绘制背景图片到居中位置
            screen.blit(background_image, background_image_pos)

        # 使用新的字体渲染作者信息
        author_text = author_font.render("简约小球练习模拟器", True, (255, 255, 255))
        screen.blit(author_text, (10, 10))

        for i in range(len(labels)):
            label = font.render(labels[i], True, (255, 255, 255))
            screen.blit(label, (WIDTH // 2 - 150 - label.get_width(), start_y + i * 60))  
            input_box = pygame.Rect(WIDTH // 2, start_y + i * 60, 140, 32)
            pygame.draw.rect(screen, (255, 255, 255), input_box, 2)
            txt_surface = font.render(values[i], True, (255, 255, 255))
            screen.blit(txt_surface, (input_box.x + 5, input_box.y + 5))
            input_boxes.append(input_box)

        pygame.draw.rect(screen, (0, 255, 0), start_button)
        start_text = font.render("开始训练", True, (255, 255, 255))
        screen.blit(start_text, (start_button.centerx - start_text.get_width() // 2, start_button.centery - start_text.get_height() // 2))

        # 绘制退出按钮
        pygame.draw.rect(screen, (255, 0, 0), exit_button)
        exit_text = font.render("退出", True, (255, 255, 255))
        screen.blit(exit_text, (exit_button.centerx - exit_text.get_width() // 2, exit_button.centery - exit_text.get_height() // 2))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.mixer.music.stop()  # 停止播放音乐
                pygame.quit()
                return None
            if event.type == pygame.MOUSEBUTTONDOWN:
                if start_button.collidepoint(event.pos):
                    try:
                        pygame.mixer.music.stop()  # 开始游戏时停止播放音乐
                        ball_radius = int(values[0])
                        ball_num = int(values[1])
                        respawn_time = int(values[2])
                        practice_num = int(values[3])
                        return ball_radius, ball_num, respawn_time, practice_num
                    except ValueError:
                        continue
                # 处理退出按钮点击事件
                if exit_button.collidepoint(event.pos):
                    pygame.mixer.music.stop()  # 退出时停止播放音乐
                    pygame.quit()
                    return None
                active = None
                for i, box in enumerate(input_boxes):
                    if box.collidepoint(event.pos):
                        if 0 <= i < len(values):
                            active = i
            if event.type == pygame.KEYDOWN and active is not None and 0 <= active < len(values):
                if event.key == pygame.K_BACKSPACE:
                    values[active] = values[active][:-1]
                elif event.unicode.isdigit():
                    values[active] += event.unicode

        pygame.display.flip()

# 游戏结束页面
def show_end_page(score, clicked_count):
    hit_rate = score / clicked_count * 100 if clicked_count > 0 else 0
    end_text = font.render(f"训练结束！命中率: {hit_rate:.2f}%，总点击次数: {clicked_count}", True, (255, 255, 255))
    exit_button = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 + 50, 100, 50)
    restart_button = pygame.Rect(WIDTH // 2 + 50, HEIGHT // 2 + 50, 100, 50)

    running = True
    while running:
        screen.fill((0, 0, 0))
        screen.blit(end_text, (WIDTH // 2 - end_text.get_width() // 2, HEIGHT // 2 - end_text.get_height() // 2))
        pygame.draw.rect(screen, (255, 0, 0), exit_button)
        pygame.draw.rect(screen, (0, 255, 0), restart_button)
        exit_text = font.render("退出", True, (255, 255, 255))
        restart_text = font.render("重新开始", True, (255, 255, 255))
        screen.blit(exit_text, (exit_button.centerx - exit_text.get_width() // 2, exit_button.centery - exit_text.get_height() // 2))
        screen.blit(restart_text, (restart_button.centerx - restart_text.get_width() // 2, restart_button.centery - restart_text.get_height() // 2))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return False
            if event.type == pygame.MOUSEBUTTONDOWN:
                if exit_button.collidepoint(event.pos):
                    pygame.quit()
                    return False
                if restart_button.collidepoint(event.pos):
                    return True

        pygame.display.flip()

# 主游戏循环
def game_loop(ball_radius, ball_num, respawn_time, practice_num):
    # 创建一个球
    x = random.randint(ball_radius, WIDTH - ball_radius)
    y = random.randint(ball_radius, HEIGHT - ball_radius)
    ball = Ball(x, y, ball_radius, (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))

    clock = pygame.time.Clock()
    running = True
    score = 0
    clicked_count = 0
    start_time = time.time()

    # 预渲染静态文本
    hit_rate_prefix = font.render("命中率: ", True, (255, 255, 255))
    countdown_prefix = font.render("倒计时: ", True, (255, 255, 255))
    remaining_prefix = font.render("剩余小球数: ", True, (255, 255, 255))

    while running and clicked_count < practice_num:
        screen.fill((0, 0, 0))
        current_time = time.time()

        # 显示数据面板，调整位置
        hit_rate = score / clicked_count * 100 if clicked_count > 0 else 0
        remaining_balls = practice_num - clicked_count
        
        # 渲染动态文本部分
        hit_rate_value = font.render(f"{hit_rate:.2f}%", True, (255, 255, 255))
        countdown_value = font.render(f"{practice_num - clicked_count} 次", True, (255, 255, 255))
        remaining_value = font.render(f"{remaining_balls}", True, (255, 255, 255))
        
        # 绘制文本
        screen.blit(hit_rate_prefix, (10, 10))
        screen.blit(hit_rate_value, (10 + hit_rate_prefix.get_width(), 10))
        screen.blit(countdown_prefix, (10, 35))
        screen.blit(countdown_value, (10 + countdown_prefix.get_width(), 35))
        screen.blit(remaining_prefix, (10, 60))
        screen.blit(remaining_value, (10 + remaining_prefix.get_width(), 60))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                clicked_count += 1  # 每次点击都增加总点击次数
                if ball.is_clicked(event.pos):
                    score += 1  # 命中时增加得分
                    ball.visible = False
                    ball.last_disappear_time = current_time
                    if click_sound:
                        try:
                            click_sound.play()
                        except pygame.error as e:
                            error_msg = f"播放音效失败: {e}"
                            print(error_msg)
                            logging.error(error_msg)

        if not ball.visible and current_time - ball.last_disappear_time >= respawn_time:
            ball.visible = True
            ball.x = random.randint(ball_radius, WIDTH - ball_radius)
            ball.y = random.randint(ball_radius, HEIGHT - ball_radius)

        ball.draw(screen)

        pygame.display.flip()
        # 增加帧率到120以提高响应性
        clock.tick(120)adius, WIDTH - ball_radius)
            ball.y = random.randint(ball_radius, HEIGHT - ball_radius)

        ball.draw(screen)

        pygame.display.flip()
        # 增加帧率到120以提高响应性
        clock.tick(120)

    if clicked_count == practice_num:
        restart = show_end_page(score, clicked_count)
        if restart:
            params = show_start_page()
            if params:
                ball_radius, ball_num, respawn_time, practice_num = params
                game_loop(ball_radius, ball_num, respawn_time, practice_num)


# 主程序循环
while True:
    params = show_start_page()
    if params:
        ball_radius, ball_num, respawn_time, practice_num = params
        game_loop(ball_radius, ball_num, respawn_time, practice_num)
    else:
        break
