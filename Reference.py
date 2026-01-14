from PySide6 import QtGui
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QPushButton, QMessageBox, 
                               QFileDialog, QInputDialog, QDialog, QVBoxLayout, QRadioButton, 
                               QFileDialog, QInputDialog, QDialog, QVBoxLayout, QRadioButton, 
                               QLineEdit, QLabel, QDialogButtonBox, QButtonGroup, QHBoxLayout)

from google import genai
from google.genai import types

GOOGLE_API_KEY = "AIzaSyA1JMTzY37on1jvACjbu9_reZopD5nImZA" # User to fill this in for Google AI Studio

import docx
import datetime
import random
import requests
import json
import os
import sys

punctuation_mark = [',', ':', ';', '.', '!', '?']

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

class ApiKeyDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("API Config")
        self.setFixedWidth(400)
        
        layout = QVBoxLayout(self)
        
        # Provider Selection
        provider_label = QLabel("Select API Provider:")
        layout.addWidget(provider_label)
        
        self.radio_zhipu = QRadioButton("Zhipu AI")
        self.radio_google = QRadioButton("Google AI Studio")
        self.radio_zhipu.setChecked(True)
        
        self.btn_group = QButtonGroup(self)
        self.btn_group.addButton(self.radio_zhipu)
        self.btn_group.addButton(self.radio_google)
        
        layout.addWidget(self.radio_zhipu)
        layout.addWidget(self.radio_google)
        
        # API Key Input
        self.key_label = QLabel("API Key:")
        layout.addWidget(self.key_label)
        
        self.key_input = QLineEdit()
        layout.addWidget(self.key_input)
        
        # Button Box
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        # Connect signals
        self.radio_zhipu.toggled.connect(self.toggle_input)
        self.radio_google.toggled.connect(self.toggle_input)
        
        # Initialize state
        self.toggle_input()
        
    def toggle_input(self):
        if self.radio_google.isChecked():
            self.key_input.setEnabled(False)
            self.key_input.setPlaceholderText("Using configured GOOGLE_API_KEY")
        else:
            self.key_input.setEnabled(True)
            self.key_input.setPlaceholderText("Enter Zhipu API Key")
            
    def get_data(self):
        provider = "google" if self.radio_google.isChecked() else "zhipu"
        return provider, self.key_input.text().strip()

class TestWindows(QWidget):
    def __init__(self): # 定义类的属性
        super(TestWindows, self).__init__()
        self.def_width = 1080
        self.def_height = 720

        self.main_windown = QMainWindow() # 创建一个基本窗口
        self.api_key = "" # Initialize API Key storage

    def init_main_widget(self): # 定义类的方法
        pixmap = QtGui.QPixmap(resource_path("res/images/whale.ico"))
        self.main_windown.setWindowIcon(pixmap) 
        self.main_windown.setFixedSize(self.def_width, self.def_height) # 界面大小
        self.main_windown.setWindowTitle("出题帮_选词填空") # 界面标题

        self.btn_load_content = QPushButton(self.main_windown)
        self.btn_load_content.setText("导入文本")
        self.btn_load_content.move(100, self.def_height - 50) # 确认按键位置
        self.btn_load_content.clicked.connect(self.slot_load_content) # 点击效果

        self.btn_export_content = QPushButton(self.main_windown) # 创建按钮
        self.btn_export_content.setText("导出文本")
        self.btn_export_content.move(self.def_width - 200, self.def_height - 50)
        self.btn_export_content.clicked.connect(self.slot_export_word) # 点击效果 与方法链接

        # self.slot_load_content()

    def slot_load_content(self):
        try:
            file_path, _ = QFileDialog.getOpenFileName(self.main_windown, "选择文本文件", "./", "Text Files (*.txt);;All Files (*)")
            if not file_path:
                return

            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            words = content.split(' ')
            self.btn_word_list:dict = {}

            row_start_pos = 10
            col_start_pos = 10
            row_cur_pos = row_start_pos
            col_cur_pos = col_start_pos

            # 字体设置
            font = QFont("Courier New", 10) # 设置字体
            fm = QtGui.QFontMetrics(font)
            
            # 行高
            row_height = 30
            # 行间距
            row_space = 10
            # 按钮内边距
            btn_padding = 15

            for word in words:
                mark = ''
                if len(word) > 1 and word[-1] in punctuation_mark:
                    mark = word[-1]
                    word = word[:-1]
                
                # 计算单词按钮宽度
                text_width = fm.horizontalAdvance(word)
                btn_width = text_width + btn_padding
                # 确保最小宽度，方便点击
                if btn_width < 25: 
                    btn_width = 25

                btn_word = QPushButton(self.main_windown)
                btn_word.setFixedSize(btn_width, row_height)
                if (row_cur_pos + btn_width > self.def_width - row_start_pos):
                    row_cur_pos = row_start_pos
                    col_cur_pos = col_cur_pos + row_height + row_space
                btn_word.move(row_cur_pos, col_cur_pos)

                btn_word.setFont(font)
                btn_word.setText(word)
                btn_word.clicked.connect(self.slot_word_display_switch)
                btn_word.show()
                self.btn_word_list[btn_word] = word

                row_cur_pos = row_cur_pos + btn_width

                # 标点符号
                if mark != '':
                    # 计算标点宽度
                    mark_width = fm.horizontalAdvance(mark) + 10 # 标点稍微紧凑点
                    if mark_width < 15:
                        mark_width = 15
                        
                    btn_mark = QPushButton(self.main_windown)
                    btn_mark.setFixedSize(mark_width, row_height)
                    btn_mark.move(row_cur_pos, col_cur_pos)

                    btn_mark.setFont(font)
                    btn_mark.setText(mark)
                    btn_mark.setEnabled(False)
                    btn_mark.show()
                    self.btn_word_list[btn_mark] = mark

                    row_cur_pos = row_cur_pos + mark_width

                # 空格占位 (稍微小一点)
                btn_space = QPushButton(self.main_windown)
                space_width = 15
                btn_space.setFixedSize(space_width, row_height)
                btn_space.move(row_cur_pos, col_cur_pos)

                btn_space.setFont(font)
                btn_space.setText(" ")
                btn_space.hide()
                self.btn_word_list[btn_space] = " "

                row_cur_pos = row_cur_pos + space_width

            # 导入文本后，禁用导入按钮
            # TODO：暂时不支持重复导入文本
            self.btn_load_content.setEnabled(False)
        except Exception as e:
            print(e)

    def slot_export_word(self):
        # 1. Get Configuration via Dialog
        dialog = ApiKeyDialog(self.main_windown)
        if dialog.exec() == QDialog.Accepted:
            provider, input_key = dialog.get_data()
        else:
            return # User cancelled

        # 2. Configure based on provider
        if provider == "zhipu":
            if not input_key and not self.api_key:
                 QMessageBox.warning(self.main_windown, 'Warning', 'API Key is required for Zhipu AI.')
                 return
            if input_key:
                self.api_key = input_key
            current_key = self.api_key
            api_url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
            
        elif provider == "google":
            current_key = GOOGLE_API_KEY
            if not current_key:
                QMessageBox.warning(self.main_windown, 'Warning', 'GOOGLE_API_KEY is not set in the code.')
                return
            # Google Gemini SDK does not need explicit URL usually, uses default. 

        try:
            # 3. Pre-process text (Identify answers and blanks)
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
            
            # 4. Generate Distractors Loop
            questions_data = [] 
            
            self.main_windown.setWindowTitle("Generating questions... (API Requesting)")
            QApplication.processEvents()

            for i, answer in enumerate(answers):
                print(f"Generating distractors for: {answer} using {provider}")
                
                # Zhipu Logic
                if provider == "zhipu":
                    prompt = f"The user is learning English. The target word is '{answer}'. The context sentence is: '{full_context}'. Please generate 3 synonyms or confusing words for '{answer}' that fit grammatically but are semantically incorrect or less appropriate in this specific context. Return ONLY a JSON array of strings, e.g. [\"word1\", \"word2\", \"word3\"]."
                    try:
                        headers = {
                            "Authorization": f"Bearer {current_key}",
                            "Content-Type": "application/json"
                        }
                        data = {
                            "model": "glm-4",
                            "messages": [
                                {"role": "system", "content": "You are a helpful English teacher assistant. You always answer in valid JSON."},
                                {"role": "user", "content": prompt}
                            ],
                            "stream": False
                        }
                        response = requests.post(api_url, headers=headers, json=data)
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
                            print("Zhipu API Error:", response_json)
                            distractors = ["API_Error", "API_Error", "API_Error"]
                    except Exception as e:
                        print(f"Zhipu Call Failed: {e}")
                        distractors = ["Err1", "Err2", "Err3"]

                # Google Logic
                elif provider == "google":
                    prompt = f"The user is learning English. The target word is '{answer}'. The context sentence is: '{full_context}'. Please generate 3 synonyms or confusing words for '{answer}' that fit grammatically but are semantically incorrect or less appropriate in this specific context. Return ONLY a JSON array of strings, e.g. [\"word1\", \"word2\", \"word3\"]."
                    try:
                        client = genai.Client(api_key=current_key)
                        response = client.models.generate_content(
                            model='gemini-2.5-flash',
                            contents=prompt,
                            config=types.GenerateContentConfig(
                                response_mime_type='application/json'
                            )
                        )
                        
                        content_str = response.text
                        # Clean and parse JSON
                        try:
                            # 尝试直接解析
                            distractors = json.loads(content_str)
                            # 如果返回的是Object而不是Array，尝试提取
                            if isinstance(distractors, dict):
                                # 某些情况下可能返回 {"distractors": [...]} 或类似
                                if len(distractors.values()) > 0:
                                     # 尝试取第一个 value 如果它是 list
                                    first_val = next(iter(distractors.values()))
                                    if isinstance(first_val, list):
                                        distractors = first_val
                        except json.JSONDecodeError:
                            # Fallback extraction logic
                            start_idx = content_str.find('[')
                            end_idx = content_str.rfind(']') + 1
                            if start_idx != -1 and end_idx != -1:
                                distractors = json.loads(content_str[start_idx:end_idx])
                            else:
                                distractors = ["ParseError1", "ParseError2", "ParseError3"]
                                
                    except Exception as e:
                        print(f"Google Call Failed: {e}")
                        distractors = ["Err1", "Err2", "Err3"]

                # Ensure 3 distractors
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
                
                self.main_windown.setWindowTitle(f"Generating questions ({i+1}/{len(answers)})...")
                QApplication.processEvents()

            self.main_windown.setWindowTitle("出题帮_选词填空")

            # 3. 生成 Word 文档
            now_time = datetime.datetime.now()
            file_name = "选词填空_{}_{}_{}_{}_{}_{}.docx".format(now_time.year, now_time.month, now_time.day, now_time.hour, now_time.minute, now_time.second)
            doc = docx.Document()
            
            # 3.1 替换文本中的占位符为 (__1__)
            final_text = processed_content
            for i in range(len(answers)):
                final_text = final_text.replace("{__BLANK__}", f" (__ {i+1} __) ", 1)
            
            doc.add_paragraph(final_text)
            doc.add_paragraph("\nQuestions:\n")

            # 3.2 写入题目
            for i, q_data in enumerate(questions_data):
                idx = i + 1
                ops = q_data['options']
                # A=0, B=1, C=2, D=3
                # 格式: 1. A) word  B) word ...
                question_line = f"{idx}. A) {ops[0]}    B) {ops[1]}    C) {ops[2]}    D) {ops[3]}"
                doc.add_paragraph(question_line)

            # 3.3 (可选) 写入答案页
            doc.add_page_break()
            doc.add_paragraph("Answer Key:\n")
            keys = ['A', 'B', 'C', 'D']
            for i, q_data in enumerate(questions_data):
                correct_letter = keys[q_data['correct_idx']]
                doc.add_paragraph(f"{i+1}. {correct_letter}")

            # 确保 output 文件夹存在
            output_dir = os.path.join(os.getcwd(), "output")
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)

            save_path = os.path.join(output_dir, file_name)
            doc.save(save_path)
            QMessageBox.information(self.main_windown, '提示', f'导出成功！\n文件保存为: {save_path}')

        except Exception as e:
            print(e)
            QMessageBox.critical(self.main_windown, '错误', f'导出出错: {str(e)}')

    def slot_word_display_switch(self):
        button = self.sender()
        if button.text() != "_____":
            button.setText("_____")
        else:
            button.setText(self.btn_word_list[button])

    def run(self):
        self.main_windown.show()

if __name__ == "__main__":
    app = QApplication()
    app_windown = TestWindows()
    app_windown.init_main_widget()
    app_windown.run()
    app.exec()