import tkinter as tk
from tkinter import ttk, messagebox
import serial
import serial.tools.list_ports
import threading
import re
import time

class MasterSerialApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Master Scale Monitor")
        self.root.geometry("650x550")
        
        self.ser = None
        self.is_reading = False
        self.pattern = re.compile(r"([A-D])\s*(-?\d*\.?\d+)") #
        self.latest_values = {"A": "0.00", "B": "0.00", "C": "0.00", "D": "0.00"}
        self.last_raw = "Disconnected"

        self.setup_ui()
        self.root.bind('<Key-0>', lambda e: self.send_zero()) # Hotkey '0' to zero
        self.root.after(50, self.update_gui)

    def setup_ui(self):
        # Control Panel
        ctrl = ttk.Frame(self.root, padding="10")
        ctrl.pack(fill=tk.X)

        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(ctrl, textvariable=self.port_var, width=12)
        self.port_combo.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(ctrl, text="↻", width=3, command=self.refresh_ports).pack(side=tk.LEFT)
        
        self.btn_conn = ttk.Button(ctrl, text="Connect", command=self.toggle_conn)
        self.btn_conn.pack(side=tk.LEFT, padx=10)

        # THE ZERO BUTTON
        ttk.Button(ctrl, text="ZERO ALL (HotKey: 0)", command=self.send_zero).pack(side=tk.RIGHT, padx=10)

        # Display Grid
        disp = ttk.Frame(self.root, padding="10")
        disp.pack(fill=tk.BOTH, expand=True)
        self.labels = []
        names = ["Scale A", "Scale B", "Scale C", "Scale D"]
        
        for i, name in enumerate(names):
            f = ttk.LabelFrame(disp, text=name, padding="10")
            f.grid(row=i//2, column=i%2, sticky="nsew", padx=5, pady=5)
            disp.columnconfigure(i%2, weight=1)
            disp.rowconfigure(i//2, weight=1)
            
            lbl = ttk.Label(f, text="---", font=("Arial", 30, "bold"))
            lbl.pack()
            self.labels.append(lbl)

        self.log_lbl = ttk.Label(self.root, text="Raw: ---", font=("Courier", 9))
        self.log_lbl.pack(side=tk.BOTTOM, fill=tk.X, padx=10)
        self.refresh_ports()

    def send_zero(self):
        if self.ser and self.ser.is_open:
            self.ser.write(b"zero\n") # Sends zero command to Arduino
            self.last_raw = "COMMAND SENT: ZERO"

    def read_loop(self):
        while self.is_reading and self.ser:
            try:
                while self.ser.in_waiting > 0: # Drains buffer to prevent lag
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    for char, val in self.pattern.findall(line):
                        self.latest_values[char] = val
                    self.last_raw = line
            except: break
            time.sleep(0.001)

    def update_gui(self):
        keys = ["A", "B", "C", "D"]
        for i, k in enumerate(keys):
            self.labels[i].config(text=self.latest_values[k])
        self.log_lbl.config(text=f"Raw: {self.last_raw}")
        self.root.after(50, self.update_gui) #

    def refresh_ports(self):
        ports = serial.tools.list_ports.comports()
        self.port_combo['values'] = [p.device for p in ports]
        if ports: self.port_combo.current(0)

    def toggle_conn(self):
        if not self.is_reading:
            try:
                self.ser = serial.Serial(self.port_var.get(), 115200, timeout=0.1)
                self.is_reading = True
                self.btn_conn.config(text="Disconnect")
                threading.Thread(target=self.read_loop, daemon=True).start()
            except Exception as e: messagebox.showerror("Error", str(e))
        else:
            self.is_reading = False
            if self.ser: self.ser.close()
            self.ser = None
            self.btn_conn.config(text="Connect")

if __name__ == "__main__":
    root = tk.Tk()
    app = MasterSerialApp(root)
    root.mainloop()