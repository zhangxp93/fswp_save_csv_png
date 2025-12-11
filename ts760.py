import socket
import time
from typing import Literal


class Ts760:
    def __init__(self, server_ip:str=None, config_path="config.yaml",server_port=8000):
        if server_ip:
            self.server_ip = server_ip
            self.server_port = server_port
        else:
            from common import load_config
            self.config = load_config(config_path)
            # 明确从 TS760 配置中提取 server_ip 和 server_port
            self.ts760_config = self.config.get("instruments", {}).get("TS760", {})
            self.server_ip = self.ts760_config.get("server_ip")  # 使用子键
            self.server_port = self.ts760_config.get("server_port")  # 使用子键
            print("ip:",self.server_ip,"port:",self.server_port)
            if not self.ts760_config:
                raise ValueError("仪器地址未在配置文件中找到")
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        max_attempts = 10
        self.server_ip = self.server_ip
        self.server_port = self.server_port

        # 尝试连接到服务器
        self.connect_to_server(max_attempts)

    def connect_to_server(self, max_attempts:int=10):
        attempt = 0
        while attempt < max_attempts:
            try:
                # 创建 socket 对象
                self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.client_socket.connect((self.server_ip, self.server_port))
                self.client_socket.send(b"*IDN?")
                time.sleep(0.01)
                response = self.client_socket.recv(1024)
                if response:
                    print(f"收到响应：{response.decode('utf-8')},连接成功")
                    return
                else:
                    raise Exception("没有收到响应")
            except Exception as e:
                print(f"尝试连接失败：{e}，将在2秒后重试...")
                attempt += 1
                time.sleep(2)
        print(f"达到最大尝试次数 {max_attempts}，连接失败。")

    def set_ts760_1(self, server_ip, server_port):
        cycle_count = 10
        count1 = 0
        while count1 < cycle_count:
            try:
                self.client_socket.connect((server_ip, server_port))
                self.client_socket.send(b"*IDN?")
                time.sleep(0.1)
                response = self.client_socket.recv(1024)
                time.sleep(0.001)
                print(f"收到响应：{response.decode('utf-8')},连接成功")
                return True
            except Exception as e:
                print(f"尝试连接失败：{e}，将在2秒后重试...")
                count1 += 1
                time.sleep(2)

    def set_setn(self, setn):
        """
        设定工作温区为高温
        :param setn: 0，高温；1，常温；2，低温。
        :return:
        """
        command = f"SETN {setn}".encode('utf-8')
        self.client_socket.send(command)
        # self.client_socket.send(b"SETN 2")
        time.sleep(0.001)

    def query_dut_temp(self):
        max_retries = 10  # 直接在函数内设置最大重试次数
        retries = 0

        while retries < max_retries:
            try:
                # 检查是否连接依然存在
                if self.client_socket.fileno() == -1:
                    print("连接已被关闭")
                    return None

                self.client_socket.send(b"TMPD?")
                response = self.client_socket.recv(128)
                response = response.decode('utf-8').strip()
                time.sleep(0.1)

                if not response:
                    print("接收到的响应为空")
                    retries += 1
                    continue

                # 假设温度数据是纯数字或带有小数点的字符串
                if not (
                        response.replace('-', '', 1).replace('.', '', 1).isdigit()):
                    print(f"无效的响应: {response}")
                    retries += 1
                    continue

                print(f"DUT温度为：{response}")
                return response

            except socket.error as e:
                print(f"捕获到socket错误: {e}")
                retries += 1
                time.sleep(0.1)  # 等待一段时间后重试

            retries += 1

        print("超过最大重试次数，无法获取有效温度值")
        return -99

    def query_step_temp(self):
        """
        查看当前设定温度值
        :return:
        """
        self.client_socket.send(b"SETP?")
        response = self.client_socket.recv(30)
        time.sleep(0.001)
        set_temp = float(response.decode('utf-8'))
        print(f"当前温度已设置为：{set_temp}")
        return set_temp


    def set_temp(self, setp):
        """
        设定温度,nn有效值为对应温区有效值，手动界面需配合SETN命令使用
        :param setp:
        :return:
        """

        if setp <= 0:
            self.client_socket.send(b"SETN 2")
            # 此处不能增加延时
            command = f"SETP {setp}".encode('utf-8')
            self.client_socket.send(command)
            print(f"当前设定温度值为：{setp}")
        if setp >= 35:
            self.client_socket.send(b"SETN 0")
            command = f"SETP {setp}".encode('utf-8')
            self.client_socket.send(command)
            print(f"当前设定温度值为：{setp}")
        else:
            self.client_socket.send(b"SETN 1")
            command = f"SETP {setp}".encode('utf-8')
            self.client_socket.send(command)
            print(f"当前设定温度值为：{setp}")

    def set_flow_on_off(self, on_off:Literal[1,0]):
        """
        设置吹气开关
        :param on_off: 0关闭,1打开
        :return:
        """
        self.client_socket.send(f'FLOW {on_off}'.encode('utf-8'))

    def set_flwm(self, value: int):
        """
        设置吹气开关
        :param value: 设定流量nn有效数字4-18,单位为SCFM(1SCFM=28.3L/min)
        :return:
        """
        self.client_socket.send(f'FLWM {value}'.encode('utf-8'))
        time.sleep(0.01)

    def set_soak(self, value: int):
        """
        设定温度保持时间，nn=1-9999秒
        :param value: nn=1-9999秒
        :return:
        """
        self.client_socket.send(f'SOAK {value}'.encode('utf-8'))
        time.sleep(0.01)

    def set_head(self, value: int):
        """

        :param value: 0降下，1抬起
        :return:
        """
        self.client_socket.send(f'HEAD {value}'.encode('utf-8'))
        time.sleep(0.01)

    def close(self):
        self.client_socket.close()
        print("关闭仪器")
        time.sleep(0.001)

    def __enter__(self):
        """进入上下文时自动连接"""
        self.connect_to_server()
        return self
    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文时自动断开连接"""
        self.close()



if __name__ == '__main__':
    ts760 = Ts760(config_path='config.yaml')
    with ts760:
        ts760.set_temp(+25)
    with ts760:
        ts760.query_step_temp()





