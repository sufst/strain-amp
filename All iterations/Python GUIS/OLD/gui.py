import tkinter as tk
from tkinter import ttk, messagebox
import serial
import serial.tools.list_ports
import threading
import re
import time

class SerialMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Serial Data Monitor (Debug Mode)")
        self.root.geometry("600x450")
        
        self.ser = None
        self.is_reading = False
        
        # IMPROVED REGEX:
        # 1. \s* allows for optional spaces (e.g. "A 123" or "A123")
        # 2. \d+ captures any number of digits (0 to 99999+)
        self.pattern = re.compile(r"A\s*(\d+)\s*B\s*(\d+)\s*C\s*(\d+)\s*D\s*(\d+)")

        self.setup_ui()
        
    def setup_ui(self):
        # --- Top Control Bar ---
        control_frame = ttk.Frame(self.root, padding="10")
        control_frame.pack(fill=tk.X)

        ttk.Label(control_frame, text="Port:").pack(side=tk.LEFT, padx=(0, 5))
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(control_frame, textvariable=self.port_var, width=15)
        self.port_combo.pack(side=tk.LEFT, padx=(0, 10))
        
        refresh_btn = ttk.Button(control_frame, text="↻", width=3, command=self.refresh_ports)
        refresh_btn.pack(side=tk.LEFT, padx=(0, 15))

        ttk.Label(control_frame, text="Baud:").pack(side=tk.LEFT, padx=(0, 5))
        self.baud_var = tk.StringVar(value="9600")
        self.baud_combo = ttk.Combobox(control_frame, textvariable=self.baud_var, 
                                       values=["9600", "115200"], width=10)
        self.baud_combo.pack(side=tk.LEFT, padx=(0, 15))

        self.btn_connect = ttk.Button(control_frame, text="Connect", command=self.toggle_connection)
        self.btn_connect.pack(side=tk.LEFT)

        # --- Main Display Area ---
        display_frame = ttk.Frame(self.root, padding="20")
        display_frame.pack(fill=tk.BOTH, expand=True)
        
        display_frame.columnconfigure(0, weight=1)
        display_frame.columnconfigure(1, weight=1)
        display_frame.rowconfigure(0, weight=1)
        display_frame.rowconfigure(1, weight=1)

        self.val_labels = []
        channels = ["Channel 1 (A)", "Channel 2 (B)", "Channel 3 (C)", "Channel 4 (D)"]

        for i, title in enumerate(channels):
            frame = ttk.LabelFrame(display_frame, text=title, padding="10")
            frame.grid(row=i//2, column=i%2, padx=10, pady=10, sticky="nsew")
            
            lbl = ttk.Label(frame, text="---", font=("Helvetica", 24, "bold"), foreground="#333")
            lbl.pack(expand=True)
            self.val_labels.append(lbl)

        # --- Debug Console on GUI ---
        # I added this so you can see the raw data on the GUI itself
        log_frame = ttk.LabelFrame(self.root, text="Raw Incoming Data", padding="5")
        log_frame.pack(fill=tk.X, padx=10, pady=5)
        self.log_lbl = ttk.Label(log_frame, text="Waiting for connection...", font=("Courier", 10))
        self.log_lbl.pack(anchor="w")

        self.refresh_ports()

    def refresh_ports(self):
        ports = serial.tools.list_ports.comports()
        self.port_combo['values'] = [port.device for port in ports]
        if ports: self.port_combo.current(0)

    def toggle_connection(self):
        if self.ser is None:
            try:
                self.ser = serial.Serial(self.port_var.get(), int(self.baud_var.get()), timeout=1)
                self.is_reading = True
                self.btn_connect.config(text="Disconnect")
                threading.Thread(target=self.read_serial_loop, daemon=True).start()
            except Exception as e:
                messagebox.showerror("Error", str(e))
        else:
            self.is_reading = False
            if self.ser: self.ser.close()
            self.ser = None
            self.btn_connect.config(text="Connect")

    def read_serial_loop(self):
        while self.is_reading and self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting > 0:
                    # Read the raw line
                    raw_line = self.ser.readline()
                    
                    # 1. Decode (Handle errors if garbage bytes appear on startup)
                    line_str = raw_line.decode('utf-8', errors='ignore').strip()
                    
                    # 2. DEBUG PRINT: Look at your Python Console/Terminal!
                    print(f"Received: '{line_str}'") 

                    if line_str:
                        self.root.after(0, self.parse_and_update, line_str)
            except Exception as e:
                print(f"Error: {e}")
                break
            time.sleep(0.01)

    def parse_and_update(self, data_str):
        # Update the raw data label
        self.log_lbl.config(text=f"Last Line: {data_str}")

        # METHOD 2: Robust Search
        # This looks for "A" followed by any digits, "B" followed by digits, etc.
        # It doesn't care if they are connected or separated by spaces.
        
        # Find value for A
        val_a = re.search(r"A\s*(\d+)", data_str)
        # Find value for B
        val_b = re.search(r"B\s*(\d+)", data_str)
        # Find value for C
        val_c = re.search(r"C\s*(\d+)", data_str)
        # Find value for D
        val_d = re.search(r"D\s*(\d+)", data_str)

        # Update Channel 1 (A)
        if val_a:
            self.val_labels[0].config(text=val_a.group(1))
            
        # Update Channel 2 (B)
        if val_b:
            self.val_labels[1].config(text=val_b.group(1))

        # Update Channel 3 (C)
        if val_c:
            self.val_labels[2].config(text=val_c.group(1))

        # Update Channel 4 (D)
        if val_d:
            self.val_labels[3].config(text=val_d.group(1))

if __name__ == "__main__":
    root = tk.Tk()
    app = SerialMonitorApp(root)
    root.mainloop()