import tkinter as tk
from tkinter import messagebox
import sys
import os

# PySide6 imports
from PySide6 import QtGui
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QPushButton, QMessageBox, 
                               QFileDialog, QDialog, QVBoxLayout, QLabel)
from PySide6.QtCore import Qt

import docx
import datetime
import random
import requests
import json

# LingYa AI API 配置 - 请填入你的 API Key
LINGYA_API_KEY = "sk-Cg2qsSpHKhVL6A4mfe2bCvgYxDOrNlZg7laxEGYsd7cf0Bo1"  # 在这里填入你的 LingYa API Key
LINGYA_API_URL = "https://api.lingyaai.cn/v1/chat/completions"

# ===================== 图标设置 =====================
# 请在下方填入你的图标文件路径（支持 .ico 格式）
APP_ICON_FILE = "image/App_image.ico"  # <-- 图标文件（相对于image文件夹）
# ===================================================

# ===================== 背景图片设置 =====================
# 语法填空窗口背景图片路径（支持 .png, .jpg, .jpeg, .bmp 格式）
GRAMMAR_BG_FILE = "image/Grammer_Cloze_Background.jpeg"  # <-- 语法填空窗口背景图片
CLOZE_BG_FILE = "image/Cloze_Background.png"    # <-- 完型填空窗口背景图片
# ======================================================

punctuation_mark = [',', ':', ';', '.', '!', '?']


def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


class ClozeTestWindow(QWidget):
    """完型填空窗口类 - 使用 LingYa AI API"""
    def __init__(self, main_tk_window=None):
        super(ClozeTestWindow, self).__init__()
        self.def_width = 1080
        self.def_height = 720
        self.main_window = QMainWindow()
        self.btn_word_list = {}
        self.main_tk_window = main_tk_window  # 保存主窗口引用

    def init_main_widget(self):
        # 设置窗口图标
        icon_path = resource_path(APP_ICON_FILE)
        if os.path.exists(icon_path):
            try:
                icon = QtGui.QIcon(icon_path)
                self.main_window.setWindowIcon(icon)
            except:
                pass
        self.main_window.setFixedSize(self.def_width, self.def_height)
        self.main_window.setWindowTitle("出题帮_选词填空")

        # 创建中央 widget
        self.central_widget = QWidget(self.main_window)
        self.main_window.setCentralWidget(self.central_widget)
        self.central_widget.setFixedSize(self.def_width, self.def_height)

        # 设置背景图片
        bg_path = resource_path(CLOZE_BG_FILE)
        if os.path.exists(bg_path):
            self.bg_label = QLabel(self.central_widget)
            self.bg_label.setGeometry(0, 0, self.def_width, self.def_height)
            pixmap = QtGui.QPixmap(bg_path)
            scaled_pixmap = pixmap.scaled(self.def_width, self.def_height, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            self.bg_label.setPixmap(scaled_pixmap)
            self.bg_label.lower()  # 放到最底层

        # 按钮样式 - 80% 不透明度
        self.button_style = """
            QPushButton {
                background-color: rgba(240, 240, 240, 204);
                border: 1px solid rgba(180, 180, 180, 204);
                border-radius: 4px;
                padding: 5px;
                color: black;
            }
            QPushButton:hover {
                background-color: rgba(230, 230, 230, 220);
            }
            QPushButton:pressed {
                background-color: rgba(200, 200, 200, 220);
            }
        """

        # 返回按钮 - 左上角箭头（120x45）
        self.btn_back = QPushButton(self.central_widget)
        self.btn_back.setText("← 返回")
        self.btn_back.setFont(QFont("KaiTi", 12))
        self.btn_back.move(10, 10)
        self.btn_back.setFixedSize(120, 45)
        self.btn_back.setStyleSheet(self.button_style)
        self.btn_back.clicked.connect(self.slot_go_back)

        self.btn_load_content = QPushButton(self.central_widget)
        self.btn_load_content.setText("导入文本")
        self.btn_load_content.setFont(QFont("KaiTi", 12))
        self.btn_load_content.setFixedSize(120, 45)
        self.btn_load_content.move(50, self.def_height - 60)
        self.btn_load_content.setStyleSheet(self.button_style)
        self.btn_load_content.clicked.connect(self.slot_load_content)

        self.btn_export_content = QPushButton(self.central_widget)
        self.btn_export_content.setText("导出文本")
        self.btn_export_content.setFont(QFont("KaiTi", 12))
        self.btn_export_content.setFixedSize(120, 45)
        self.btn_export_content.move(self.def_width - 140, self.def_height - 60)
        self.btn_export_content.setStyleSheet(self.button_style)
        self.btn_export_content.clicked.connect(self.slot_export_word)

    def slot_load_content(self):
        try:
            file_path, _ = QFileDialog.getOpenFileName(self.main_window, "选择文本文件", "./", "Text Files (*.txt);;All Files (*)")
            if not file_path:
                return

            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            words = content.split(' ')
            self.btn_word_list = {}

            row_start_pos = 10
            col_start_pos = 60  # 向下移动100像素
            row_cur_pos = row_start_pos
            col_cur_pos = col_start_pos

            font = QFont("Courier New", 10)
            fm = QtGui.QFontMetrics(font)
            
            row_height = 30
            row_space = 10
            btn_padding = 15

            for word in words:
                mark = ''
                if len(word) > 1 and word[-1] in punctuation_mark:
                    mark = word[-1]
                    word = word[:-1]
                
                text_width = fm.horizontalAdvance(word)
                btn_width = text_width + btn_padding
                if btn_width < 25: 
                    btn_width = 25

                btn_word = QPushButton(self.central_widget)
                btn_word.setFixedSize(btn_width, row_height)
                if (row_cur_pos + btn_width > self.def_width - row_start_pos):
                    row_cur_pos = row_start_pos
                    col_cur_pos = col_cur_pos + row_height + row_space
                btn_word.move(row_cur_pos, col_cur_pos)

                btn_word.setFont(font)
                btn_word.setStyleSheet(self.button_style)
                btn_word.setText(word)
                btn_word.clicked.connect(self.slot_word_display_switch)
                btn_word.show()
                self.btn_word_list[btn_word] = word

                row_cur_pos = row_cur_pos + btn_width

                if mark != '':
                    mark_width = fm.horizontalAdvance(mark) + 10
                    if mark_width < 15:
                        mark_width = 15
                        
                    btn_mark = QPushButton(self.central_widget)
                    btn_mark.setFixedSize(mark_width, row_height)
                    btn_mark.move(row_cur_pos, col_cur_pos)

                    btn_mark.setFont(font)
                    btn_mark.setText(mark)
                    btn_mark.setStyleSheet(self.button_style)
                    btn_mark.setEnabled(False)
                    btn_mark.show()
                    self.btn_word_list[btn_mark] = mark

                    row_cur_pos = row_cur_pos + mark_width

                btn_space = QPushButton(self.central_widget)
                space_width = 15
                btn_space.setFixedSize(space_width, row_height)
                btn_space.move(row_cur_pos, col_cur_pos)

                btn_space.setFont(font)
                btn_space.setText(" ")
                btn_space.hide()
                self.btn_word_list[btn_space] = " "

                row_cur_pos = row_cur_pos + space_width

            self.btn_load_content.setEnabled(False)
        except Exception as e:
            print(e)

    def slot_export_word(self):
        # 检查 API Key
        if not LINGYA_API_KEY:
            QMessageBox.warning(self.main_window, 'Warning', 'LINGYA_API_KEY 未设置！\n请在代码中填入你的 LingYa API Key。')
            return

        try:
            full_text_list = []
            processed_content = ""
            answers = [] 
            prev_was_blank = False
            
            for button in self.btn_word_list.keys():
                original_word = self.btn_word_list[button]
                full_text_list.append(original_word)
                
                is_blank = (button.text() == "_____")
                
                if is_blank:
                    if prev_was_blank:
                        answers[-1] += " " + original_word
                    else:
                        answers.append(original_word)
                        processed_content += "{__BLANK__}" 
                    prev_was_blank = True
                else:
                    processed_content += button.text()
                    prev_was_blank = False

            full_context = "".join(full_text_list)
            
            questions_data = [] 
            
            self.main_window.setWindowTitle("Generating questions... (API Requesting)")
            QApplication.processEvents()

            for i, answer in enumerate(answers):
                print(f"Generating distractors for: {answer} using LingYa AI")
                
                prompt = f"The user is learning English. The target word is '{answer}'. The context sentence is: '{full_context}'. Please generate 3 synonyms or confusing words for '{answer}' that fit grammatically but are semantically incorrect or less appropriate in this specific context. Return ONLY a JSON array of strings, e.g. [\"word1\", \"word2\", \"word3\"]."
                
                try:
                    headers = {
                        "Authorization": f"Bearer {LINGYA_API_KEY}",
                        "Content-Type": "application/json"
                    }
                    data = {
                        "model": "deepseek-v3.2",
                        "messages": [
                            {"role": "system", "content": "You are a helpful English teacher assistant. You always answer in valid JSON."},
                            {"role": "user", "content": prompt}
                        ],
                        "stream": False
                    }
                    response = requests.post(LINGYA_API_URL, headers=headers, json=data)
                    response_json = response.json()
                    
                    if 'choices' in response_json:
                        content_str = response_json['choices'][0]['message']['content']
                        start_idx = content_str.find('[')
                        end_idx = content_str.rfind(']') + 1
                        if start_idx != -1 and end_idx != -1:
                            distractors = json.loads(content_str[start_idx:end_idx])
                        else:
                            distractors = ["OptionA", "OptionB", "OptionC"]
                    else:
                        print("LingYa API Error:", response_json)
                        distractors = ["API_Error", "API_Error", "API_Error"]
                except Exception as e:
                    print(f"LingYa Call Failed: {e}")
                    distractors = ["Err1", "Err2", "Err3"]

                if not isinstance(distractors, list):
                    distractors = ["FormatErr1", "FormatErr2", "FormatErr3"]
                while len(distractors) < 3:
                    distractors.append("N/A")
                distractors = distractors[:3]
                
                options = distractors + [answer]
                random.shuffle(options)
                correct_index = options.index(answer) 
                
                questions_data.append({
                    "answer": answer,
                    "options": options,
                    "correct_idx": correct_index
                })
                
                self.main_window.setWindowTitle(f"Generating questions ({i+1}/{len(answers)})...")
                QApplication.processEvents()

            self.main_window.setWindowTitle("出题帮_选词填空")

            now_time = datetime.datetime.now()
            file_name = "选词填空_{}_{}_{}_{}_{}_{}.docx".format(now_time.year, now_time.month, now_time.day, now_time.hour, now_time.minute, now_time.second)
            doc = docx.Document()
            
            final_text = processed_content
            for i in range(len(answers)):
                final_text = final_text.replace("{__BLANK__}", f" (__ {i+1} __) ", 1)
            
            doc.add_paragraph(final_text)
            doc.add_paragraph("\nQuestions:\n")

            for i, q_data in enumerate(questions_data):
                idx = i + 1
                ops = q_data['options']
                question_line = f"{idx}. A) {ops[0]}    B) {ops[1]}    C) {ops[2]}    D) {ops[3]}"
                doc.add_paragraph(question_line)

            doc.add_page_break()
            doc.add_paragraph("Answer Key:\n")
            keys = ['A', 'B', 'C', 'D']
            for i, q_data in enumerate(questions_data):
                correct_letter = keys[q_data['correct_idx']]
                doc.add_paragraph(f"{i+1}. {correct_letter}")

            output_dir = os.path.join(os.getcwd(), "output")
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)

            save_path = os.path.join(output_dir, file_name)
            doc.save(save_path)
            QMessageBox.information(self.main_window, '提示', f'导出成功！\n文件保存为: {save_path}')

        except Exception as e:
            print(e)
            QMessageBox.critical(self.main_window, '错误', f'导出出错: {str(e)}')

    def slot_word_display_switch(self):
        button = self.sender()
        if button.text() != "_____":
            button.setText("_____")
        else:
            button.setText(self.btn_word_list[button])

    def slot_go_back(self):
        """返回主窗口"""
        self.main_window.close()  # 关闭完型填空窗口
        if self.main_tk_window:
            self.main_tk_window.deiconify()  # 显示主窗口
        QApplication.instance().quit()  # 退出 Qt 事件循环

    def run(self):
        self.main_window.show()


class GrammarFillWindow(QWidget):
    """语法填空窗口类 - 使用 LingYa AI API"""
    def __init__(self, main_tk_window=None):
        super(GrammarFillWindow, self).__init__()
        self.def_width = 1080
        self.def_height = 720
        self.main_window = QMainWindow()
        self.btn_word_list = {}
        self.main_tk_window = main_tk_window  # 保存主窗口引用

    def init_main_widget(self):
        # 设置窗口图标
        icon_path = resource_path(APP_ICON_FILE)
        if os.path.exists(icon_path):
            try:
                icon = QtGui.QIcon(icon_path)
                self.main_window.setWindowIcon(icon)
            except:
                pass
        self.main_window.setFixedSize(self.def_width, self.def_height)
        self.main_window.setWindowTitle("出题帮_语法填空")

        # 创建中央 widget
        self.central_widget = QWidget(self.main_window)
        self.main_window.setCentralWidget(self.central_widget)
        self.central_widget.setFixedSize(self.def_width, self.def_height)

        # 设置背景图片
        bg_path = resource_path(GRAMMAR_BG_FILE)
        if os.path.exists(bg_path):
            self.bg_label = QLabel(self.central_widget)
            self.bg_label.setGeometry(0, 0, self.def_width, self.def_height)
            pixmap = QtGui.QPixmap(bg_path)
            scaled_pixmap = pixmap.scaled(self.def_width, self.def_height, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            self.bg_label.setPixmap(scaled_pixmap)
            self.bg_label.lower()  # 放到最底层

        # 按钮样式 - 80% 不透明度 (rgba 的 alpha 值为 204 = 255 * 0.8)
        button_style = """
            QPushButton {
                background-color: rgba(240, 240, 240, 204);
                border: 1px solid rgba(180, 180, 180, 204);
                border-radius: 4px;
                padding: 5px;
                color: black;
            }
            QPushButton:hover {
                background-color: rgba(230, 230, 230, 220);
            }
            QPushButton:pressed {
                background-color: rgba(200, 200, 200, 220);
            }
        """

        # 返回按钮 - 左上角箭头（120x45）
        self.btn_back = QPushButton(self.central_widget)
        self.btn_back.setText("← 返回")
        self.btn_back.setFont(QFont("KaiTi", 12))
        self.btn_back.move(10, 10)
        self.btn_back.setFixedSize(120, 45)
        self.btn_back.setStyleSheet(button_style)
        self.btn_back.clicked.connect(self.slot_go_back)

        self.btn_load_content = QPushButton(self.central_widget)
        self.btn_load_content.setText("导入文本")
        self.btn_load_content.setFont(QFont("KaiTi", 12))
        self.btn_load_content.setFixedSize(120, 45)
        self.btn_load_content.move(50, self.def_height - 60)
        self.btn_load_content.setStyleSheet(button_style)
        self.btn_load_content.clicked.connect(self.slot_load_content)

        self.btn_export_content = QPushButton(self.central_widget)
        self.btn_export_content.setText("导出文本")
        self.btn_export_content.setFont(QFont("KaiTi", 12))
        self.btn_export_content.setFixedSize(120, 45)
        self.btn_export_content.move(self.def_width - 140, self.def_height - 60)
        self.btn_export_content.setStyleSheet(button_style)
        self.btn_export_content.clicked.connect(self.slot_export_word)
        
        # 保存按钮样式供后续单词按钮使用
        self.button_style = button_style

    def slot_load_content(self):
        try:
            file_path, _ = QFileDialog.getOpenFileName(self.main_window, "选择文本文件", "./", "Text Files (*.txt);;All Files (*)")
            if not file_path:
                return

            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            words = content.split(' ')
            self.btn_word_list = {}

            row_start_pos = 10
            col_start_pos = 70  # 留出返回按钮的空间
            row_cur_pos = row_start_pos
            col_cur_pos = col_start_pos

            font = QFont("Courier New", 10)
            fm = QtGui.QFontMetrics(font)
            
            row_height = 30
            row_space = 10
            btn_padding = 15

            for word in words:
                mark = ''
                if len(word) > 1 and word[-1] in punctuation_mark:
                    mark = word[-1]
                    word = word[:-1]
                
                text_width = fm.horizontalAdvance(word)
                btn_width = text_width + btn_padding
                if btn_width < 25: 
                    btn_width = 25

                btn_word = QPushButton(self.central_widget)
                btn_word.setFixedSize(btn_width, row_height)
                if (row_cur_pos + btn_width > self.def_width - row_start_pos):
                    row_cur_pos = row_start_pos
                    col_cur_pos = col_cur_pos + row_height + row_space
                btn_word.move(row_cur_pos, col_cur_pos)

                btn_word.setFont(font)
                btn_word.setText(word)
                btn_word.setStyleSheet(self.button_style)
                btn_word.clicked.connect(self.slot_word_display_switch)
                btn_word.show()
                self.btn_word_list[btn_word] = word

                row_cur_pos = row_cur_pos + btn_width

                if mark != '':
                    mark_width = fm.horizontalAdvance(mark) + 10
                    if mark_width < 15:
                        mark_width = 15
                        
                    btn_mark = QPushButton(self.central_widget)
                    btn_mark.setFixedSize(mark_width, row_height)
                    btn_mark.move(row_cur_pos, col_cur_pos)

                    btn_mark.setFont(font)
                    btn_mark.setText(mark)
                    btn_mark.setStyleSheet(self.button_style)
                    btn_mark.setEnabled(False)
                    btn_mark.show()
                    self.btn_word_list[btn_mark] = mark

                    row_cur_pos = row_cur_pos + mark_width

                btn_space = QPushButton(self.central_widget)
                space_width = 15
                btn_space.setFixedSize(space_width, row_height)
                btn_space.move(row_cur_pos, col_cur_pos)

                btn_space.setFont(font)
                btn_space.setText(" ")
                btn_space.hide()
                self.btn_word_list[btn_space] = " "

                row_cur_pos = row_cur_pos + space_width

            self.btn_load_content.setEnabled(False)
        except Exception as e:
            print(e)

    def slot_export_word(self):
        # 检查 API Key
        if not LINGYA_API_KEY:
            QMessageBox.warning(self.main_window, 'Warning', 'LINGYA_API_KEY 未设置！\n请在代码中填入你的 LingYa API Key。')
            return

        try:
            processed_content = ""
            answers = []  # 存储原词
            
            for button in self.btn_word_list.keys():
                original_word = self.btn_word_list[button]
                
                # 检查是否是被选中的填空
                if button.text() == "_____":
                    answers.append(original_word)
                    processed_content += "{__BLANK__}"
                else:
                    processed_content += button.text()

            if not answers:
                QMessageBox.warning(self.main_window, '提示', '请先点击需要挖空的单词！')
                return

            # 调用 AI 获取每个单词的原型
            base_forms = []
            self.main_window.setWindowTitle("正在获取单词原型...")
            QApplication.processEvents()
            
            for i, answer in enumerate(answers):
                base_form = self.get_base_form(answer)
                base_forms.append(base_form)
                self.main_window.setWindowTitle(f"正在获取单词原型 ({i+1}/{len(answers)})...")
                QApplication.processEvents()

            self.main_window.setWindowTitle("出题帮_语法填空")

            # 替换占位符为 ______(原型) 格式
            final_text = processed_content
            for base_form in base_forms:
                final_text = final_text.replace("{__BLANK__}", f" ______({base_form}) ", 1)

            now_time = datetime.datetime.now()
            file_name = "语法填空_{}_{}_{}_{}_{}_{}.docx".format(now_time.year, now_time.month, now_time.day, now_time.hour, now_time.minute, now_time.second)
            doc = docx.Document()
            
            doc.add_paragraph(final_text)
            
            doc.add_page_break()
            doc.add_paragraph("Answer Key:\n")
            for i, answer in enumerate(answers):
                doc.add_paragraph(f"{i+1}. {answer}")

            output_dir = os.path.join(os.getcwd(), "output")
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)

            save_path = os.path.join(output_dir, file_name)
            doc.save(save_path)
            QMessageBox.information(self.main_window, '提示', f'导出成功！\n文件保存为: {save_path}')

        except Exception as e:
            print(e)
            QMessageBox.critical(self.main_window, '错误', f'导出出错: {str(e)}')

    def get_base_form(self, word):
        """调用 AI 获取单词原型"""
        if not LINGYA_API_KEY:
            return word  # 没有 API Key 则返回原词
        
        try:
            prompt = f"What is the base form (lemma) of the English word '{word}'? Return ONLY the base form word itself, nothing else. For example: 'running' -> 'run', 'went' -> 'go', 'better' -> 'good'."
            
            headers = {
                "Authorization": f"Bearer {LINGYA_API_KEY}",
                "Content-Type": "application/json"
            }
            data = {
                "model": "deepseek-v3.2",
                "messages": [
                    {"role": "system", "content": "You are a helpful assistant. Return only the base form of the word, nothing else."},
                    {"role": "user", "content": prompt}
                ],
                "stream": False
            }
            response = requests.post(LINGYA_API_URL, headers=headers, json=data, timeout=10)
            response_json = response.json()
            
            if 'choices' in response_json:
                base_form = response_json['choices'][0]['message']['content'].strip()
                # 清理可能的多余内容
                base_form = base_form.split('\n')[0].strip().strip('"\'').lower()
                return base_form
            else:
                return word
        except Exception as e:
            print(f"获取原型失败: {e}")
            return word

    def slot_word_display_switch(self):
        button = self.sender()
        if button.text() != "_____":
            button.setText("_____")
        else:
            button.setText(self.btn_word_list[button])

    def slot_go_back(self):
        """返回主窗口"""
        self.main_window.close()  # 关闭语法填空窗口
        if self.main_tk_window:
            self.main_tk_window.deiconify()  # 显示主窗口
        QApplication.instance().quit()  # 退出 Qt 事件循环

    def run(self):
        self.main_window.show()


def on_grammar_click(main_window):
    """语法填空按钮点击事件 - 启动语法填空窗口"""
    global grammar_app, grammar_window
    main_window.withdraw()  # 隐藏主窗口
    
    grammar_app = QApplication.instance()
    if grammar_app is None:
        grammar_app = QApplication([])
    
    grammar_window = GrammarFillWindow(main_window)  # 传递主窗口引用
    grammar_window.init_main_widget()
    grammar_window.run()
    grammar_app.exec()


def on_cloze_click(main_window):
    """完型填空按钮点击事件 - 启动完型填空窗口"""
    global cloze_app, cloze_window
    main_window.withdraw()  # 隐藏主窗口
    
    cloze_app = QApplication.instance()
    if cloze_app is None:
        cloze_app = QApplication([])
    
    cloze_window = ClozeTestWindow(main_window)  # 传递主窗口引用
    cloze_window.init_main_widget()
    cloze_window.run()
    cloze_app.exec()


def create_centered_window():
    """创建一个占屏幕三分之二大小并居中的窗口"""
    root = tk.Tk()
    root.title("出题帮")
    
    # 设置窗口图标
    icon_path = resource_path(APP_ICON_FILE)
    if os.path.exists(icon_path):
        try:
            root.iconbitmap(icon_path)
        except Exception as e:
            print(f"设置图标失败: {e}")
    
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    
    window_width = int(screen_width / 5)
    window_height = int(screen_height / 10)
    
    x = (screen_width - window_width) // 2
    y = (screen_height - window_height) // 2
    
    root.geometry(f"{window_width}x{window_height}+{x}+{y}")
    
    frame = tk.Frame(root)
    frame.pack(fill=tk.BOTH, expand=True)
    
    frame.columnconfigure(0, weight=1)
    frame.columnconfigure(1, weight=1)
    frame.rowconfigure(0, weight=1)
    
    left_button = tk.Button(frame, text="语法填空", font=("Microsoft YaHei", 16), command=lambda: on_grammar_click(root))
    left_button.grid(row=0, column=0, sticky="nsew")
    
    right_button = tk.Button(frame, text="完型填空", font=("Microsoft YaHei", 16), command=lambda: on_cloze_click(root))
    right_button.grid(row=0, column=1, sticky="nsew")
    
    return root


if __name__ == "__main__":
    window = create_centered_window()
    window.mainloop()
