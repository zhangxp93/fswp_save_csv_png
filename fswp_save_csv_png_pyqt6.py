import sys
import threading
import time

import numpy as np
import os
import json
import yaml
import traceback  # 添加用于详细错误追踪
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QRadioButton, QButtonGroup, QFileDialog,
                             QMessageBox,
                             QGridLayout, QGroupBox, QFrame, QSizePolicy,
                             QProgressBar,
                             QComboBox, QDialog, QTextEdit)
from PyQt6.QtCore import Qt, pyqtSignal, QObject, QThread
from PyQt6.QtGui import QIcon, QFont, QPixmap

from Fswp import Fswp
from ts760_set import Ts760Set

# 配置文件路径 - 使用绝对路径确保文件位置固定
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "fswp_app_config.json")
print(f"配置文件路径: {CONFIG_FILE}")


# 为不同的测试模式创建专用的工作线程类
class ManualTestWorker(QThread):
    """手动测试线程"""
    progress_updated = pyqtSignal(str)  # 进度更新信号
    progress_value = pyqtSignal(int)  # 进度条值信号
    finished = pyqtSignal(bool, str)  # 完成信号，带成功标志和消息

    def __init__(self, file_name, temp, save_path, instrument_address):
        super().__init__()
        self.file_name = file_name
        self.temp = temp
        self.save_path = save_path
        self.instrument_address = instrument_address

    def run(self):
        try:
            # 发送进度信息
            self.progress_updated.emit("正在测试中...")
            self.progress_value.emit(10)

            # 设置温度值字符串
            temp_str = '+' + str(self.temp) if self.temp > 0 else str(
                self.temp)

            # 发送进度信息
            self.progress_updated.emit("正在执行测量...")
            self.progress_value.emit(30)

            # 执行实际测试
            fswp = Fswp(self.instrument_address)
            fswp.save_csv_png(f"{self.save_path}\\{self.file_name}_{temp_str}")
            time.sleep(0.5)
            fswp.set_to_load()

            # 完成
            self.progress_value.emit(100)
            self.finished.emit(True, "测试完成")
        except Exception as e:
            self.finished.emit(False, str(e))


class AutoTestWorker(QThread):
    """自动测试线程"""
    progress_updated = pyqtSignal(str)  # 进度更新信号
    progress_value = pyqtSignal(int)  # 进度条值信号
    finished = pyqtSignal(bool, str)  # 完成信号，带成功标志和消息

    def __init__(self, file_name, start_temp, end_temp, step_temp, save_path,
                 instrument_address):
        super().__init__()
        self.file_name = file_name
        self.start_temp = start_temp
        self.end_temp = end_temp
        self.step_temp = step_temp
        self.save_path = save_path
        self.instrument_address = instrument_address

    def run(self):
        try:
            # 初始化
            self.progress_updated.emit("自动测试初始化...")
            self.progress_value.emit(5)

            # 计算温度列表
            temp_list = [round(f, 2) for f in np.arange(self.start_temp,
                                                        self.end_temp + self.step_temp,
                                                        self.step_temp)]

            try:
                # 初始化温度控制器
                ts760set = Ts760Set(config_path="config.yaml")

                # 遍历每个温度点
                for i, temp in enumerate(temp_list):
                    # 计算进度百分比 (5-90)
                    progress_percent = 5 + int((i / len(temp_list)) * 85)
                    progress_msg = f"正在测试: 温度 {temp}°C ({i + 1}/{len(temp_list)})"

                    # 发送进度更新
                    self.progress_updated.emit(progress_msg)
                    self.progress_value.emit(progress_percent)

                    # 设置温度并执行测试
                    ts760set.set_temp(temp)
                    temp_str = '+' + str(temp) if temp > 0 else str(temp)

                    # 使用FSWP执行测试
                    fswp = Fswp(self.instrument_address)
                    fswp.save_csv_png(
                        f"{self.save_path}\\{self.file_name}_{temp_str}")
                    time.sleep(0.2)
                    fswp.set_to_load()


                # 恢复温度控制器到默认状态
                self.progress_updated.emit("测试完成，恢复初始状态...")
                ts760set.set_temp(+25)
                ts760set.set_head(0)

            except Exception as e:
                # 捕获FSWP或温度控制相关异常
                self.finished.emit(False, f"测试设备错误: {str(e)}")
                return

            # 完成
            self.progress_value.emit(100)
            self.finished.emit(True, "测试完成")
        except Exception as e:
            # 捕获其他一般异常
            self.finished.emit(False, str(e))


class FswpApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FSWP 数据采集工具")
        self.setGeometry(100, 100, 700, 500)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QLabel {
                font-size: 12px;
                font-weight: bold;
                color: #333333;
            }
            QLineEdit {
                padding: 8px;
                border: 1px solid #cccccc;
                border-radius: 4px;
                background-color: white;
                selection-background-color: #0078d7;
            }
            QPushButton {
                background-color: #0078d7;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #005fa3;
            }
            QPushButton:pressed {
                background-color: #004c82;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 4px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QRadioButton {
                font-size: 12px;
                spacing: 5px;
            }
            QRadioButton::indicator {
                width: 15px;
                height: 15px;
            }
            QProgressBar {
                border: 1px solid #cccccc;
                border-radius: 4px;
                text-align: center;
                background-color: #f0f0f0;
            }
            QProgressBar::chunk {
                background-color: #0078d7;
                border-radius: 3px;
            }
        """)

        # 线程和状态属性
        self.worker = None
        self.is_running = False

        # 添加路径缓存机制
        self.last_saved_path = ""

        # 加载仪器配置
        self.instruments = self.load_instruments_config()

        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # 创建文件配置组
        file_group = QGroupBox("文件配置")
        file_layout = QGridLayout()
        file_layout.setVerticalSpacing(10)
        file_layout.setHorizontalSpacing(15)

        # 保存路径输入框及选择按钮
        path_label = QLabel("保存路径:")
        self.path_entry = QLineEdit()
        self.path_entry.setMinimumWidth(350)
        self.path_entry.setPlaceholderText("请选择文件保存路径...")
        path_button = QPushButton("浏览...")
        path_button.setFixedWidth(100)
        path_button.clicked.connect(self.select_path)

        file_layout.addWidget(path_label, 0, 0)
        file_layout.addWidget(self.path_entry, 0, 1)
        file_layout.addWidget(path_button, 0, 2)

        # 文件名输入框
        file_label = QLabel("文件名:")
        self.file_entry = QLineEdit()
        self.file_entry.setMinimumWidth(350)
        self.file_entry.setPlaceholderText("请输入文件名...")
        self.file_entry.setText("G_80M_UEW3045_10uf_3.4V_SIOA201_4.7uf")

        file_layout.addWidget(file_label, 1, 0)
        file_layout.addWidget(self.file_entry, 1, 1, 1, 2)
        file_group.setLayout(file_layout)

        # 创建温度配置组
        temp_group = QGroupBox("温度配置")
        temp_layout = QGridLayout()
        temp_layout.setVerticalSpacing(10)
        temp_layout.setHorizontalSpacing(15)

        # 开始温度输入框
        start_temp_label = QLabel("开始温度:")
        self.start_temp_entry = QLineEdit()
        self.start_temp_entry.setPlaceholderText("例如: -40")

        temp_layout.addWidget(start_temp_label, 0, 0)
        temp_layout.addWidget(self.start_temp_entry, 0, 1)

        # 结束温度输入框
        end_temp_label = QLabel("结束温度:")
        self.end_temp_entry = QLineEdit()
        self.end_temp_entry.setPlaceholderText("例如: 85")

        temp_layout.addWidget(end_temp_label, 0, 2)
        temp_layout.addWidget(self.end_temp_entry, 0, 3)

        # 温度步进输入框
        step_temp_label = QLabel("温度步进:")
        self.step_temp_entry = QLineEdit()
        self.step_temp_entry.setPlaceholderText("例如: 5")

        temp_layout.addWidget(step_temp_label, 1, 0)
        temp_layout.addWidget(self.step_temp_entry, 1, 1)

        # 手动测试温度输入框
        manual_temp_label = QLabel("手动测试温度:")
        self.manual_temp_entry = QLineEdit()
        self.manual_temp_entry.setText("+25")
        self.manual_temp_entry.setPlaceholderText("例如: +25")

        temp_layout.addWidget(manual_temp_label, 1, 2)
        temp_layout.addWidget(self.manual_temp_entry, 1, 3)
        temp_group.setLayout(temp_layout)

        # 添加运行模式选择组
        mode_group = QGroupBox("运行模式")
        mode_layout = QHBoxLayout()
        mode_layout.setSpacing(15)

        self.auto_radio = QRadioButton("自动模式")
        self.auto_radio.setToolTip("按温度范围自动测试")
        self.manual_radio = QRadioButton("手动模式")
        self.manual_radio.setToolTip("手动设置温度测试")
        self.manual_radio.setChecked(True)  # 默认选中手动模式

        # 创建按钮组以便于管理
        self.mode_group = QButtonGroup()
        self.mode_group.addButton(self.auto_radio)
        self.mode_group.addButton(self.manual_radio)

        mode_layout.addWidget(self.auto_radio)
        mode_layout.addWidget(self.manual_radio)
        mode_layout.addStretch()
        mode_group.setLayout(mode_layout)

        # 仪器选择下拉框
        instrument_group = QGroupBox("仪器选择")
        instrument_layout = QHBoxLayout()
        instrument_label = QLabel("选择仪器:")
        self.instrument_combo = QComboBox()
        self.instrument_combo.setMinimumWidth(300)
        self.update_instrument_list()

        instrument_layout.addWidget(instrument_label)
        instrument_layout.addWidget(self.instrument_combo)
        instrument_group.setLayout(instrument_layout)

        # 创建控制按钮组
        control_group = QGroupBox("控制")
        control_layout = QHBoxLayout()
        control_layout.setSpacing(15)

        # 开始按钮
        self.start_button = QPushButton("开始")
        self.start_button.setFixedWidth(100)
        self.start_button.clicked.connect(self.start_test)

        # 停止按钮
        self.stop_button = QPushButton("停止")
        self.stop_button.setFixedWidth(100)
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_test)

        # 配置修改按钮
        config_button = QPushButton("配置仪器地址")
        config_button.setFixedWidth(120)
        config_button.clicked.connect(self.modify_config)

        # 退出按钮
        quit_button = QPushButton("退出")
        quit_button.setFixedWidth(100)
        quit_button.clicked.connect(self.close)

        control_layout.addWidget(self.start_button)
        control_layout.addWidget(self.stop_button)
        control_layout.addWidget(config_button)
        control_layout.addWidget(quit_button)
        control_layout.addStretch()
        control_group.setLayout(control_layout)

        # 进度条
        progress_group = QGroupBox("进度")
        progress_layout = QVBoxLayout()
        progress_layout.setSpacing(10)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(25)

        self.status_label = QLabel("准备就绪")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setMinimumHeight(25)
        self.status_label.setStyleSheet(
            "QLabel { background-color: #e0e0e0; border-radius: 4px; }")

        progress_layout.addWidget(self.progress_bar)
        progress_layout.addWidget(self.status_label)
        progress_group.setLayout(progress_layout)

        # 添加所有组件到主布局
        main_layout.addWidget(file_group)
        main_layout.addWidget(temp_group)
        main_layout.addWidget(mode_group)
        main_layout.addWidget(instrument_group)
        main_layout.addWidget(control_group)
        main_layout.addWidget(progress_group)
        main_layout.addStretch()

        self.center()

        # 加载上次保存的路径
        self.load_last_path()

    def load_instruments_config(self):
        """加载仪器配置"""
        try:
            config_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "config.yaml")
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                    instruments = config.get('instruments', {})
                    # 过滤出FSWP相关的仪器
                    fswp_instruments = {k: v for k, v in instruments.items() if
                                        'FSW' in k or 'FSV' in k or 'FSP' in k}
                    return fswp_instruments
        except Exception as e:
            print(f"加载仪器配置失败: {e}")
        return {}

    def load_last_path(self):
        """加载上次保存的路径"""
        try:
            print(f"尝试加载路径配置文件: {CONFIG_FILE}")
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    last_path = config.get('last_path', '')
                    print(f"从配置读取到的路径: {last_path}")
                    if last_path:
                        # 检查路径是否存在，但即使不存在也先设置
                        if not os.path.exists(last_path):
                            print(f"警告：路径不存在: {last_path}")
                        self.path_entry.setText(last_path)
                        # 更新缓存的路径
                        self.last_saved_path = last_path
                        print(f"已设置路径: {last_path}")
                    else:
                        print("配置文件中没有找到有效路径")
            else:
                print(f"配置文件不存在: {CONFIG_FILE}")
        except Exception as e:
            print(f"加载路径配置时出错: {e}")
            print(traceback.format_exc())  # 打印完整错误堆栈

    def save_last_path(self):
        """保存当前路径到配置文件"""
        try:
            current_path = self.path_entry.text()
            print(f"准备保存路径: {current_path}")

            # 如果路径为空或与上次保存的相同，则跳过
            if not current_path:
                print("路径为空，未保存")
                return

            if current_path == self.last_saved_path:
                print(f"路径未变化，跳过保存: {current_path}")
                return

            config = {}
            if os.path.exists(CONFIG_FILE):
                try:
                    with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                        config = json.load(f)
                        print(f"已加载现有配置: {config}")
                except Exception as e:
                    print(f"加载现有配置失败: {e}")

            # 检查配置中的路径是否与当前路径相同
            if config.get('last_path') == current_path:
                print(f"配置中路径相同，跳过保存: {current_path}")
                self.last_saved_path = current_path
                return

            config['last_path'] = current_path
            print(f"更新后的配置: {config}")

            # 确保目录存在
            os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)

            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(config, f)
                print(f"已保存配置到: {CONFIG_FILE}")

            # 更新缓存的路径
            self.last_saved_path = current_path
        except Exception as e:
            print(f"保存路径配置时出错: {e}")
            print(traceback.format_exc())  # 打印完整错误堆栈

    def select_path(self):
        path = QFileDialog.getExistingDirectory(self, "选择保存路径")
        if path:
            # 替换"/"为"\"
            path = path.replace("/", "\\")

            # 分割路径
            path_parts = path.split("\\")

            # 保留驱动器盘符并删除前两级目录
            if len(path_parts) > 2:
                # 检查第一部分是否为驱动器盘符（如Y:）
                if ":" in path_parts[0]:
                    # # 保留驱动器盘符，删除接下来的两级目录
                    # new_path_parts = [path_parts[0]] + path_parts[3:]

                    new_path_parts = [path_parts[0]] + path_parts[1:]   # 不删除路径
                    path = "\\".join(new_path_parts)
                else:
                    # 如果没有驱动器盘符，仍删除前两级目录
                    path = "\\".join(path_parts[2:])

            # 修正路径中可能出现的连续多个反斜杠
            while "\\\\" in path:
                path = path.replace("\\\\", "\\")

            self.path_entry.setText(path)

            # 保存当前选择的路径
            self.save_last_path()

    def update_status(self, message):
        """更新状态消息"""
        self.status_label.setText(message)

    def update_progress(self, value):
        """更新进度条值"""
        self.progress_bar.setValue(value)

    def handle_finished(self, success, message):
        """处理测试完成事件"""
        self.is_running = False
        self.start_button.setEnabled(True)
        self.start_button.setText("开始测试")

        # 根据测试结果显示不同消息
        if success:
            self.update_status("测试完成")
            QMessageBox.information(self, "完成", message)
        else:
            self.update_status("测试出错")
            QMessageBox.critical(self, "错误",
                                 f"测试过程中发生错误: {message}")

    def start_test(self):
        """启动测试"""
        # 如果已经在运行，则返回
        if self.is_running:
            return

        # 验证输入
        if not self.path_entry.text():
            QMessageBox.warning(self, "警告", "请选择保存路径")
            return

        if not self.file_entry.text():
            QMessageBox.warning(self, "警告", "请输入文件名")
            return

        # 获取选择的仪器地址
        instrument_address = self.instrument_combo.currentData()
        if not instrument_address:
            QMessageBox.warning(self, "警告", "请选择有效的仪器")
            return

        # 保存当前路径，确保即使测试中断也能保存路径
        self.save_last_path()

        # 根据模式验证不同的输入并创建相应的工作线程
        try:
            if self.auto_radio.isChecked():
                # 验证自动模式的输入
                if not (
                        self.start_temp_entry.text() and self.end_temp_entry.text() and self.step_temp_entry.text()):
                    QMessageBox.warning(self, "警告",
                                        "自动模式下需要填写开始温度、结束温度和温度步进")
                    return

                # 获取输入参数
                file_name = self.file_entry.text()
                start_temp = float(self.start_temp_entry.text())
                end_temp = float(self.end_temp_entry.text())
                step_temp = float(self.step_temp_entry.text())
                save_path = self.path_entry.text()

                # 创建自动测试工作线程
                self.worker = AutoTestWorker(file_name, start_temp, end_temp,
                                             step_temp, save_path,
                                             instrument_address)
            else:
                # 验证手动模式的输入
                if not self.manual_temp_entry.text():
                    QMessageBox.warning(self, "警告", "请输入手动测试温度")
                    return

                # 获取输入参数
                file_name = self.file_entry.text()
                temp = float(self.manual_temp_entry.text())
                save_path = self.path_entry.text()

                # 创建手动测试工作线程
                self.worker = ManualTestWorker(file_name, temp, save_path,
                                               instrument_address)
        except ValueError as e:
            QMessageBox.warning(self, "输入错误",
                                f"请检查温度输入是否为有效数字: {str(e)}")
            return

        # 禁用开始按钮并更新状态
        self.start_button.setEnabled(False)
        self.start_button.setText("测试中...")
        self.is_running = True
        self.progress_bar.setValue(0)
        self.update_status("正在准备测试...")

        # 连接信号
        self.worker.progress_updated.connect(self.update_status)
        self.worker.progress_value.connect(self.update_progress)
        self.worker.finished.connect(self.handle_finished)

        # 启动线程
        self.worker.start()

    def stop_test(self):
        """停止测试"""
        if self.worker and self.is_running:
            self.worker.terminate()
            self.is_running = False
            self.start_button.setEnabled(True)
            self.start_button.setText("开始测试")
            self.update_status("测试已停止")

    def modify_config(self):
        """打开配置修改对话框"""
        dialog = ConfigDialog(self)
        dialog.exec()

    def update_instrument_list(self):
        """更新仪器列表"""
        self.instrument_combo.clear()
        if self.instruments:
            for name, address in self.instruments.items():
                self.instrument_combo.addItem(f"{name} - {address}", address)
        else:
            self.instrument_combo.addItem("未找到仪器配置", "")

    def center(self):
        """将窗口居中显示到屏幕"""
        # 获取屏幕几何信息 (使用QScreen代替弃用的QDesktopWidget)
        screen = QApplication.primaryScreen().geometry()
        # 计算窗口居中位置
        window_size = self.geometry()
        x = (screen.width() - window_size.width()) // 2
        y = (screen.height() - window_size.height()) // 2
        # 移动窗口到居中位置
        self.move(x, y)

    def closeEvent(self, event):
        """窗口关闭事件处理"""
        # 保存当前路径
        try:
            print("应用关闭，保存路径...")
            self.save_last_path()
            print("路径保存完成")
        except Exception as e:
            print(f"关闭时保存路径失败: {e}")
            print(traceback.format_exc())
        event.accept()


class ConfigDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("配置修改")
        self.setGeometry(200, 200, 500, 400)

        layout = QVBoxLayout()

        # 配置文件路径
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "config.yaml")

        # 文本编辑器
        self.text_edit = QTextEdit()
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.text_edit.setPlainText(content)
        except Exception as e:
            self.text_edit.setPlainText(f"# 无法加载配置文件: {str(e)}\n")

        layout.addWidget(self.text_edit)

        # 按钮布局
        button_layout = QHBoxLayout()

        # 保存按钮
        save_button = QPushButton("保存")
        save_button.clicked.connect(self.save_config)

        # 取消按钮
        cancel_button = QPushButton("取消")
        cancel_button.clicked.connect(self.close)

        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)

        layout.addLayout(button_layout)

        self.setLayout(layout)

        self.center()

    def center(self):
        """将窗口居中显示到屏幕"""
        # 获取屏幕几何信息 (使用QScreen代替弃用的QDesktopWidget)
        screen = QApplication.primaryScreen().geometry()
        # 计算窗口居中位置
        window_size = self.geometry()
        x = (screen.width() - window_size.width()) // 2
        y = (screen.height() - window_size.height()) // 2
        # 移动窗口到居中位置
        self.move(x, y)

    def save_config(self):
        """保存配置文件"""
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "config.yaml")
        try:
            content = self.text_edit.toPlainText()
            # 验证YAML格式
            yaml.safe_load(content)

            with open(config_path, 'w', encoding='utf-8') as f:
                f.write(content)

            QMessageBox.information(self, "成功", "配置已保存成功！")

            # 通知主窗口重新加载配置
            if self.parent():
                self.parent().instruments = self.parent().load_instruments_config()
                self.parent().update_instrument_list()

            self.close()
        except yaml.YAMLError as e:
            QMessageBox.critical(self, "YAML错误", f"YAML格式错误: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存失败: {str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)

    # 设置应用样式
    app.setStyle("Fusion")

    window = FswpApp()
    window.show()
    sys.exit(app.exec()) 