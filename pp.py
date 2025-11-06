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
import math
import sqlite3
import datetime
import csv
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend for saving images

# 初始化pygame
pygame.init()
# 单独初始化混音器
pygame.mixer.init()
# 初始化字体模块
pygame.font.init()

# 初始化数据库
def init_database():
    conn = sqlite3.connect('training_data.db')
    cursor = conn.cursor()
    
    # 创建训练记录主表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS training_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_time TEXT NOT NULL,
            mode TEXT NOT NULL,
            total_clicks INTEGER NOT NULL,
            hit_count INTEGER NOT NULL,
            hit_rate REAL NOT NULL,
            total_time REAL NOT NULL,
            average_reaction_time REAL NOT NULL
        )
    ''')
    
    # 创建点击详情表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS click_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            click_time REAL NOT NULL,
            reaction_time REAL NOT NULL,
            x_pos INTEGER NOT NULL,
            y_pos INTEGER NOT NULL,
            FOREIGN KEY(session_id) REFERENCES training_sessions(id)
        )
    ''')
    
    conn.commit()
    conn.close()

# 保存训练数据到数据库
def save_training_data(mode, total_clicks, hit_count, hit_rate, total_time, average_reaction_time, click_details):
    conn = sqlite3.connect('training_data.db')
    cursor = conn.cursor()
    
    # 保存主训练记录
    cursor.execute('''
        INSERT INTO training_sessions (session_time, mode, total_clicks, hit_count, hit_rate, total_time, average_reaction_time)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), mode, total_clicks, hit_count, hit_rate, total_time, average_reaction_time))
    
    session_id = cursor.lastrowid
    
    # 保存点击详情
    for click in click_details:
        cursor.execute('''
            INSERT INTO click_details (session_id, click_time, reaction_time, x_pos, y_pos)
            VALUES (?, ?, ?, ?, ?)
        ''', (session_id, click['click_time'], click['reaction_time'], click['x_pos'], click['y_pos']))
    
    conn.commit()
    conn.close()

# 生成单次训练反应时间图表
def generate_single_session_chart(session_id):
    # Get click details for the session
    conn = sqlite3.connect('training_data.db')
    cursor = conn.cursor()
    cursor.execute("SELECT reaction_time FROM click_details WHERE session_id = ? ORDER BY click_time", (session_id,))
    reaction_times = cursor.fetchall()
    conn.close()
    
    # Create x-axis (click number)
    x = list(range(1, len(reaction_times) + 1))
    y = [rt[0] for rt in reaction_times]
    
    # Create chart
    plt.figure(figsize=(8, 4))
    plt.plot(x, y, marker='o', linestyle='-', color='b')
    plt.title('Reaction Time per Click')
    plt.xlabel('Click Number')
    plt.ylabel('Reaction Time (seconds)')
    plt.grid(True)
    
    # Save as temporary image
    plt.savefig("temp_chart.png", dpi=100, bbox_inches='tight')
    plt.close()

# 生成历史对比图表
def generate_comparison_chart(session_ids):
    # Get data for each selected session
    conn = sqlite3.connect('training_data.db')
    cursor = conn.cursor()
    
    plt.figure(figsize=(8, 4))
    
    colors = ['b', 'g', 'r']  # Different colors for each session
    
    for i, session_id in enumerate(session_ids):
        # Get click details
        cursor.execute("SELECT reaction_time FROM click_details WHERE session_id = ? ORDER BY click_time", (session_id,))
        reaction_times = cursor.fetchall()
        
        # Get session info for label
        cursor.execute("SELECT session_time FROM training_sessions WHERE id = ?", (session_id,))
        session_time = cursor.fetchone()[0]
        
        # Create data
        x = list(range(1, len(reaction_times) + 1))
        y = [rt[0] for rt in reaction_times]
        
        # Plot
        plt.plot(x, y, marker='o', linestyle='-', color=colors[i], label=session_time[:19])
    
    conn.close()
    
    # Chart settings
    plt.title('Reaction Time Comparison')
    plt.xlabel('Click Number')
    plt.ylabel('Reaction Time (seconds)')
    plt.legend()
    plt.grid(True)
    
    # Save as temporary image
    plt.savefig("temp_chart.png", dpi=100, bbox_inches='tight')
    plt.close()

# 导出训练数据到CSV
def export_session_data(session_id):
    # Get session info
    conn = sqlite3.connect('training_data.db')
    cursor = conn.cursor()
    
    # Get main session data
    cursor.execute("SELECT * FROM training_sessions WHERE id = ?", (session_id,))
    session = cursor.fetchone()
    
    # Get click details
    cursor.execute("SELECT * FROM click_details WHERE session_id = ? ORDER BY click_time", (session_id,))
    clicks = cursor.fetchall()
    
    conn.close()
    
    # Export to CSV
    filename = f"training_session_{session_id}.csv"
    with open(filename, 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        
        # Write session summary
        writer.writerow(["Session ID", "Session Time", "Mode", "Total Clicks", "Hit Count", "Hit Rate", "Total Time", "Average Reaction Time"])
        writer.writerow(session)
        
        writer.writerow([])  # Empty line
        
        # Write click details
        writer.writerow(["Click ID", "Session ID", "Click Time", "Reaction Time", "X Position", "Y Position"])
        for click in clicks:
            writer.writerow(click)
    
    print(f"Session {session_id} exported to {filename}")

# 数据中心界面
def data_center():
    # Initialize matplotlib backend
    plt.switch_backend('Agg')
    
    # Tabs
    tab_single = pygame.Rect(100, 50, 200, 50)
    tab_comparison = pygame.Rect(350, 50, 200, 50)
    active_tab = "single"
    
    # Buttons
    back_button = pygame.Rect(50, HEIGHT - 70, 150, 50)
    export_button = pygame.Rect(WIDTH - 200, HEIGHT - 70, 150, 50)
    
    # Session list area
    list_area = pygame.Rect(50, 150, 300, HEIGHT - 250)
    
    # Chart area
    chart_area = pygame.Rect(400, 150, WIDTH - 450, HEIGHT - 250)
    
    # Get all training sessions
    conn = sqlite3.connect('training_data.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM training_sessions ORDER BY session_time DESC")
    sessions = cursor.fetchall()
    conn.close()
    
    # Current selected session(s)
    selected_session = None
    selected_sessions = []  # For comparison (max 3)
    
    running = True
    while running:
        screen.fill((0, 0, 0))
        
        # Draw title
        title_font = get_font(36)
        title_text = title_font.render("数据中心", True, (255, 255, 255))
        screen.blit(title_text, (WIDTH//2 - title_text.get_width()//2, 10))
        
        # Draw tabs
        if active_tab == "single":
            pygame.draw.rect(screen, (0, 255, 0), tab_single)
        else:
            pygame.draw.rect(screen, (100, 100, 100), tab_single)
        single_text = get_font(24).render("单次详情", True, (255, 255, 255))
        screen.blit(single_text, (tab_single.centerx - single_text.get_width()//2, tab_single.centery - single_text.get_height()//2))
        
        if active_tab == "comparison":
            pygame.draw.rect(screen, (0, 255, 0), tab_comparison)
        else:
            pygame.draw.rect(screen, (100, 100, 100), tab_comparison)
        comparison_text = get_font(24).render("历史对比", True, (255, 255, 255))
        screen.blit(comparison_text, (tab_comparison.centerx - comparison_text.get_width()//2, tab_comparison.centery - comparison_text.get_height()//2))
        
        # Draw session list
        pygame.draw.rect(screen, (255, 255, 255), list_area, 2)
        list_font = get_font(18)
        y_offset = 160
        for session in sessions:
            session_rect = pygame.Rect(60, y_offset, 280, 40)
            
            # Highlight selected sessions
            if active_tab == "comparison":
                if session[0] in selected_sessions:
                    pygame.draw.rect(screen, (0, 255, 0), session_rect)
                else:
                    pygame.draw.rect(screen, (50, 50, 50), session_rect)
            else:
                if selected_session == session[0]:
                    pygame.draw.rect(screen, (0, 255, 0), session_rect)
                else:
                    pygame.draw.rect(screen, (50, 50, 50), session_rect)
            
            # Session info
            session_time = session[1]
            mode = session[2]
            total_clicks = session[3]
            hit_rate = session[5]
            text = list_font.render(f"{session_time[:19]} | {mode} | {total_clicks}次 | {hit_rate:.1f}%", True, (255, 255, 255))
            screen.blit(text, (70, y_offset + 10))
            
            y_offset += 50
            if y_offset > HEIGHT - 100:
                break  # Stop if list goes beyond screen
        
        # Draw chart area
        pygame.draw.rect(screen, (255, 255, 255), chart_area, 2)
        
        # Draw buttons
        pygame.draw.rect(screen, (255, 165, 0), back_button)
        back_text = get_font(24).render("返回首页", True, (255, 255, 255))
        screen.blit(back_text, (back_button.centerx - back_text.get_width()//2, back_button.centery - back_text.get_height()//2))
        
        pygame.draw.rect(screen, (0, 0, 255), export_button)
        export_text = get_font(24).render("导出数据", True, (255, 255, 255))
        screen.blit(export_text, (export_button.centerx - export_text.get_width()//2, export_button.centery - export_text.get_height()//2))
        
        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                # Tab clicks
                if tab_single.collidepoint(event.pos):
                    active_tab = "single"
                    selected_sessions = []  # Clear comparison selections
                elif tab_comparison.collidepoint(event.pos):
                    active_tab = "comparison"
                    selected_session = None  # Clear single selection
                
                # Session list clicks
                y_offset = 160
                for session in sessions:
                    session_rect = pygame.Rect(60, y_offset, 280, 40)
                    if session_rect.collidepoint(event.pos):
                        session_id = session[0]
                        if active_tab == "comparison":
                            if session_id in selected_sessions:
                                selected_sessions.remove(session_id)  # Deselect
                            else:
                                if len(selected_sessions) < 3:
                                    selected_sessions.append(session_id)  # Select
                            # Generate comparison chart
                            if selected_sessions:
                                generate_comparison_chart(selected_sessions)
                        else:
                            selected_session = session_id
                            generate_single_session_chart(selected_session)
                    y_offset += 50
                    if y_offset > HEIGHT - 100:
                        break
                
                # Button clicks
                if back_button.collidepoint(event.pos):
                    running = False
                elif export_button.collidepoint(event.pos):
                    if active_tab == "single" and selected_session:
                        export_session_data(selected_session)
                    elif active_tab == "comparison" and selected_sessions:
                        for session_id in selected_sessions:
                            export_session_data(session_id)
        
        # Blit chart if selected
        if (active_tab == "single" and selected_session) or (active_tab == "comparison" and selected_sessions):
            try:
                chart_image = pygame.image.load("temp_chart.png")
                # Resize to fit chart area
                chart_image = pygame.transform.scale(chart_image, (chart_area.width - 20, chart_area.height - 20))
                screen.blit(chart_image, (chart_area.x + 10, chart_area.y + 10))
            except pygame.error:
                pass
        
        pygame.display.flip()
    
    # Clean up temporary chart file
    try:
        os.remove("temp_chart.png")
    except OSError:
        pass

# 跨平台字体加载
def get_font(size=24):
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
            return pygame.font.Font(path, size)
        except FileNotFoundError:
            continue
    return pygame.font.Font(None, size)

# 初始化数据库
init_database()

# 显示模式选择
MODE_FULLSCREEN = "fullscreen"
MODE_WINDOWED = "windowed"

# 模式选择界面
def show_mode_selection():
    temp_screen = pygame.display.set_mode((400, 300))
    pygame.display.set_caption("选择显示模式")
    
    # 字体设置
    mode_font = get_font(24)
    
    # 按钮设置
    button_width = 200
    button_height = 50
    fullscreen_button = pygame.Rect(100, 100, button_width, button_height)
    windowed_button = pygame.Rect(100, 200, button_width, button_height)
    
    running = True
    while running:
        temp_screen.fill((0, 0, 0))
        
        # 绘制按钮
        pygame.draw.rect(temp_screen, (0, 255, 0), fullscreen_button)
        pygame.draw.rect(temp_screen, (0, 255, 0), windowed_button)
        
        # 按钮文本
        fullscreen_text = mode_font.render("全屏模式", True, (255, 255, 255))
        windowed_text = mode_font.render("窗口模式", True, (255, 255, 255))
        
        temp_screen.blit(fullscreen_text, (fullscreen_button.centerx - fullscreen_text.get_width()//2, fullscreen_button.centery - fullscreen_text.get_height()//2))
        temp_screen.blit(windowed_text, (windowed_button.centerx - windowed_text.get_width()//2, windowed_button.centery - windowed_text.get_height()//2))
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return None
            if event.type == pygame.MOUSEBUTTONDOWN:
                if fullscreen_button.collidepoint(event.pos):
                    return MODE_FULLSCREEN
                if windowed_button.collidepoint(event.pos):
                    return MODE_WINDOWED
        
        pygame.display.flip()

# 选择显示模式
selected_mode = show_mode_selection()
if selected_mode is None:
    pygame.quit()
    sys.exit()

# 设置屏幕
if selected_mode == MODE_FULLSCREEN:
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
else:
    screen = pygame.display.set_mode((800, 600), pygame.RESIZABLE)

# 获取实际的屏幕尺寸
WIDTH, HEIGHT = screen.get_size()

pygame.display.set_caption("全屏小球点击游戏")

try:
    click_sound = pygame.mixer.Sound('click_sound.wav')
except pygame.error:
    print("音效文件加载失败，请检查文件是否存在。")
    click_sound = None

# 跨平台字体加载
def get_font(size=24):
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
            return pygame.font.Font(path, size)
        except FileNotFoundError:
            continue
    return pygame.font.Font(None, size)

font = get_font()

# 定义粒子类
class Particle:
    def __init__(self, x, y, color, speed):
        self.x = x
        self.y = y
        self.color = color
        self.speed = speed
        self.angle = random.uniform(0, 2 * 3.14159)
        self.vx = speed * random.uniform(0.5, 1.5) * 3.14159 * 2 * self.angle
        self.vy = speed * random.uniform(0.5, 1.5) * 3.14159 * 2 * self.angle
        self.life = 1.0
        self.decay = random.uniform(0.01, 0.05)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.1  # gravity
        self.life -= self.decay
        return self.life > 0

    def draw(self, screen):
        if self.life > 0:
            alpha = int(self.life * 255)
            particle_color = (self.color[0], self.color[1], self.color[2], alpha)
            pygame.draw.circle(screen, particle_color, (int(self.x), int(self.y)), 3)

# 定义得分文本类
class ScoreText:
    def __init__(self, x, y, score):
        self.x = x
        self.y = y
        self.score = score
        self.life = 1.0
        self.vy = -5
        self.ay = 0.2
        self.font = get_font(36)

    def update(self):
        self.y += self.vy
        self.vy += self.ay
        self.life -= 0.01
        return self.life > 0

    def draw(self, screen):
        if self.life > 0:
            alpha = int(self.life * 255)
            text_surface = self.font.render(f"+{self.score}", True, (255, 255, 255))
            text_surface.set_alpha(alpha)
            screen.blit(text_surface, (self.x - text_surface.get_width()//2, self.y - text_surface.get_height()//2))

# 定义波纹类
class Ripple:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.radius = 0
        self.max_radius = 50
        self.speed = 3
        self.life = 1.0

    def update(self):
        self.radius += self.speed
        self.life -= 0.02
        return self.life > 0 and self.radius < self.max_radius

    def draw(self, screen):
        if self.life > 0 and self.radius < self.max_radius:
            alpha = int(self.life * 255)
            ripple_color = (self.color[0], self.color[1], self.color[2], alpha)
            pygame.draw.circle(screen, ripple_color, (self.x, self.y), int(self.radius), 2)

# 疲劳监测相关函数
def calculate_std_dev(intervals):
    if len(intervals) < 2:
        return 0
    mean = sum(intervals) / len(intervals)
    variance = sum((x - mean) ** 2 for x in intervals) / len(intervals)
    return math.sqrt(variance)

# 初始化数据库
def init_database():
    conn = sqlite3.connect('training_data.db')
    cursor = conn.cursor()
    
    # 创建训练记录主表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS training_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_time TEXT NOT NULL,
            mode TEXT NOT NULL,
            total_clicks INTEGER NOT NULL,
            hit_count INTEGER NOT NULL,
            hit_rate REAL NOT NULL,
            total_time REAL NOT NULL,
            average_reaction_time REAL NOT NULL
        )
    ''')
    
    # 创建点击详情表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS click_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            click_time REAL NOT NULL,
            reaction_time REAL NOT NULL,
            x_pos INTEGER NOT NULL,
            y_pos INTEGER NOT NULL,
            FOREIGN KEY(session_id) REFERENCES training_sessions(id)
        )
    ''')
    
    conn.commit()
    conn.close()

# 保存训练数据到数据库
def save_training_data(mode, total_clicks, hit_count, hit_rate, total_time, average_reaction_time, click_details):
    conn = sqlite3.connect('training_data.db')
    cursor = conn.cursor()
    
    # 保存主训练记录
    cursor.execute('''
        INSERT INTO training_sessions (session_time, mode, total_clicks, hit_count, hit_rate, total_time, average_reaction_time)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), mode, total_clicks, hit_count, hit_rate, total_time, average_reaction_time))
    
    session_id = cursor.lastrowid
    
    # 保存点击详情
    for click in click_details:
        cursor.execute('''
            INSERT INTO click_details (session_id, click_time, reaction_time, x_pos, y_pos)
            VALUES (?, ?, ?, ?, ?)
        ''', (session_id, click['click_time'], click['reaction_time'], click['x_pos'], click['y_pos']))
    
    conn.commit()
    conn.close()

# 疲劳提醒弹窗
def show_fatigue_reminder(training_minutes, suggested_rest):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 128))  # 半透明黑色背景
    
    popup_width = 400
    popup_height = 200
    popup_rect = pygame.Rect((WIDTH - popup_width) // 2, (HEIGHT - popup_height) // 2, popup_width, popup_height)
    
    popup_font = get_font(24)
    button_font = get_font(20)
    
    button_width = 150
    button_height = 40
    rest_button = pygame.Rect(popup_rect.left + 25, popup_rect.bottom - 60, button_width, button_height)
    later_button = pygame.Rect(popup_rect.right - button_width - 25, popup_rect.bottom - 60, button_width, button_height)
    
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if rest_button.collidepoint(event.pos):
                    return "rest_now"
                if later_button.collidepoint(event.pos):
                    return "remind_later"
        
        screen.blit(overlay, (0, 0))
        pygame.draw.rect(screen, (255, 255, 255), popup_rect)
        
        message1 = popup_font.render(f"已连续训练 {training_minutes} 分钟", True, (0, 0, 0))
        message2 = popup_font.render(f"建议休息 {suggested_rest} 分钟", True, (0, 0, 0))
        screen.blit(message1, (popup_rect.centerx - message1.get_width()//2, popup_rect.top + 40))
        screen.blit(message2, (popup_rect.centerx - message2.get_width()//2, popup_rect.top + 80))
        
        pygame.draw.rect(screen, (255, 0, 0), rest_button)
        pygame.draw.rect(screen, (0, 255, 0), later_button)
        
        rest_text = button_font.render("立即休息", True, (255, 255, 255))
        later_text = button_font.render("稍后提醒", True, (255, 255, 255))
        screen.blit(rest_text, (rest_button.centerx - rest_text.get_width()//2, rest_button.centery - rest_text.get_height()//2))
        screen.blit(later_text, (later_button.centerx - later_text.get_width()//2, later_button.centery - later_text.get_height()//2))
        
        pygame.display.flip()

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
    # 可以替换为实际的音乐文件名和格式
    music_file = 'Lastone.WAV'  
    # 尝试使用绝对路径，确保文件能被找到
    absolute_music_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), music_file)

    try:
        # 初始化混音器并指定参数
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        
        if not os.path.isfile(absolute_music_path):
            print(f"背景音乐文件 {absolute_music_path} 不存在，请检查文件路径。")
        else:
            # 加载背景音乐
            pygame.mixer.music.load(absolute_music_path)
            pygame.mixer.music.set_volume(0.5)
            # 循环播放背景音乐
            pygame.mixer.music.play(-1)
            print(f"背景音乐文件{absolute_music_path}加载成功")
    except pygame.error as e:
        print(f"背景音乐加载失败，错误信息: {e}，请检查文件格式和权限。")
    except Exception as e:
        print(f"发生未知错误: {e}")

    input_boxes = []
    labels = ["小球半径", "小球数量", "小球重生时间(秒)", "练习个数"]
    values = ["", "", "", ""]
    start_button = pygame.Rect(WIDTH // 2 - 100, HEIGHT - 100, 200, 50)
    # 添加退出按钮
    exit_button = pygame.Rect(20, HEIGHT - 70, 100, 50)
    # 添加数据中心按钮
    data_center_button = pygame.Rect(WIDTH - 150, HEIGHT - 70, 130, 50)
    active = None
    label_input_gap = 20
    # 将内容置于页面中部
    start_y = HEIGHT // 2 - (len(labels) * 60) // 2  

    # 更完善的获取支持中文的字体函数
    def get_chinese_font():
        font_sizes = 36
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
                print(f"尝试加载字体: {path}")
                font = pygame.font.Font(path, font_sizes)
                print(f"成功加载字体: {path}")
                return font
            except FileNotFoundError:
                print(f"字体文件 {path} 未找到")
            except pygame.error as e:
                print(f"加载字体 {path} 时出错: {e}")
        
        print("未找到合适的字体，使用默认字体")
        return pygame.font.Font(None, font_sizes)

    author_font = get_chinese_font()

    try:
        # 加载背景图片，这里假设图片名为 background.jpg，你可以替换为实际文件名
        background_image = pygame.image.load('bg.jpg')
        # 定义缩小比例，你可以根据需要调整这个值
        scale_factor = 0.23   
        new_width = int(background_image.get_width() * scale_factor)
        new_height = int(background_image.get_height() * scale_factor)
        # 调整图片大小
        background_image = pygame.transform.scale(background_image, (new_width, new_height))
        # 计算图片居中显示的位置
        x = (WIDTH - new_width) // 2
        y = (HEIGHT - new_height) // 2
    except pygame.error:
        print("背景图片加载失败，请检查文件是否存在。")
        background_image = None
        x, y = 0, 0

    running = True
    while running:
        screen.fill((0, 0, 0))
        if background_image:
            # 绘制背景图片到居中位置
            screen.blit(background_image, (x, y))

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
        
        # 绘制数据中心按钮
        pygame.draw.rect(screen, (0, 0, 255), data_center_button)
        data_center_text = font.render("数据中心", True, (255, 255, 255))
        screen.blit(data_center_text, (data_center_button.centerx - data_center_text.get_width() // 2, data_center_button.centery - data_center_text.get_height() // 2))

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
                # 处理数据中心按钮点击事件
                if data_center_button.collidepoint(event.pos):
                    pygame.mixer.music.stop()  # 进入数据中心时停止播放音乐
                    data_center()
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
    global WIDTH, HEIGHT
    # 创建一个球
    x = random.randint(ball_radius, WIDTH - ball_radius)
    y = random.randint(ball_radius, HEIGHT - ball_radius)
    ball = Ball(x, y, ball_radius, (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))

    clock = pygame.time.Clock()
    running = True
    score = 0
    clicked_count = 0
    start_time = time.time()
    
    # 疲劳监测变量
    click_times = []
    fatigue_threshold = 0.5  # 标准差阈值（秒）
    last_reminder_time = 0  # 避免频繁提醒
    
    # 动画效果变量
    particles = []
    score_texts = []
    ripples = []
    
    # 数据记录变量
    click_details = []
    ball_appear_time = time.time()  # 记录小球出现时间

    while running and clicked_count < practice_num:
        screen.fill((0, 0, 0))
        current_time = time.time()
        elapsed_time = current_time - start_time

        # 显示数据面板，调整位置
        hit_rate = score / clicked_count * 100 if clicked_count > 0 else 0
        remaining_balls = practice_num - clicked_count
        hit_rate_text = font.render(f"命中率: {hit_rate:.2f}%", True, (255, 255, 255))
        countdown_text = font.render(f"倒计时: {practice_num - clicked_count} 次", True, (255, 255, 255))
        remaining_text = font.render(f"剩余小球数: {remaining_balls}", True, (255, 255, 255))
        screen.blit(hit_rate_text, (10, 10))
        screen.blit(countdown_text, (10, 35))
        screen.blit(remaining_text, (10, 60))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                clicked_count += 1  # 每次点击都增加总点击次数
                mouse_pos = event.pos
                
                # 计算反应时间
                reaction_time = current_time - ball_appear_time
                
                # 记录点击详情
                click_details.append({
                    'click_time': current_time,
                    'reaction_time': reaction_time,
                    'x_pos': mouse_pos[0],
                    'y_pos': mouse_pos[1]
                })
                
                if ball.is_clicked(mouse_pos):
                    score += 1  # 命中时增加得分
                    ball.visible = False
                    ball.last_disappear_time = current_time
                    
                    # 生成粒子效果
                    for _ in range(20):
                        particles.append(Particle(ball.x, ball.y, ball.color, 5))
                    
                    # 生成得分文本
                    score_texts.append(ScoreText(ball.x, ball.y, 1))
                    
                    # 生成波纹效果
                    ripples.append(Ripple(ball.x, ball.y, ball.color))
                    
                    if click_sound:
                        click_sound.play()
                
                # 记录点击时间用于疲劳监测
                click_times.append(current_time)
                if len(click_times) > 10:
                    click_times.pop(0)  # 只保留最近10次点击时间
            elif event.type == pygame.VIDEORESIZE:
                # 窗口大小调整事件
                WIDTH, HEIGHT = event.size
                screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)

        if not ball.visible and current_time - ball.last_disappear_time >= respawn_time:
            ball.visible = True
            ball.x = random.randint(ball_radius, WIDTH - ball_radius)
            ball.y = random.randint(ball_radius, HEIGHT - ball_radius)
            ball.color = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))  # 随机颜色
            ball_appear_time = current_time  # 更新小球出现时间

        # 更新和绘制粒子
        particles = [p for p in particles if p.update()]
        for particle in particles:
            particle.draw(screen)
        
        # 更新和绘制得分文本
        score_texts = [st for st in score_texts if st.update()]
        for score_text in score_texts:
            score_text.draw(screen)
        
        # 更新和绘制波纹
        ripples = [r for r in ripples if r.update()]
        for ripple in ripples:
            ripple.draw(screen)
        
        # 疲劳监测
        if len(click_times) >= 10:
            # 计算点击间隔
            intervals = [click_times[i+1] - click_times[i] for i in range(len(click_times)-1)]
            std_dev = calculate_std_dev(intervals)
            
            # 检查是否需要提醒
            if std_dev > fatigue_threshold:
                current_time = time.time()
                if current_time - last_reminder_time > 300:  # 每5分钟提醒一次
                    training_duration = int((current_time - start_time) / 60)
                    suggested_rest = max(5, int(training_duration / 10))  # 每10分钟训练建议休息5分钟
                    response = show_fatigue_reminder(training_duration, suggested_rest)
                    if response == "rest_now":
                        running = False
                    last_reminder_time = current_time
        
        ball.draw(screen)

        pygame.display.flip()
        clock.tick(60)

    if clicked_count == practice_num:
        # 计算统计数据
        total_time = time.time() - start_time
        hit_rate = score / clicked_count * 100 if clicked_count > 0 else 0
        
        # 计算平均反应时间
        if click_details:
            total_reaction_time = sum(click['reaction_time'] for click in click_details)
            average_reaction_time = total_reaction_time / len(click_details)
        else:
            average_reaction_time = 0
        
        # 保存数据到数据库
        save_training_data(selected_mode, clicked_count, score, hit_rate, total_time, average_reaction_time, click_details)
        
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
