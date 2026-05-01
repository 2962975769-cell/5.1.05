import tkinter as tk
from tkinter import messagebox
from gui.main_window import MainWindow
from config import Config

def main():
    try:
        # 初始化配置
        Config.initialize()
        
        # 创建主窗口
        root = tk.Tk()
        app = MainWindow(root)
        
        # 启动主循环
        root.mainloop()
    except Exception as e:
        messagebox.showerror("错误", f"应用启动失败: {str(e)}")
        raise

if __name__ == "__main__":
    main()
