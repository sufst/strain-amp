import tkinter as tk
from tkinter import ttk, messagebox
import serial
import serial.tools.list_ports
import threading
import re
import time
from collections import deque # <-- NEW IMPORT

class SerialMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Corner Weight reader")
        self.root.geometry("600x680") # Increased height slightly for the extra log lines
        
        self.ser = None
        self.is_reading = False
        
        # PROPER REGEX: Captures A-D, optional spaces, optional minus, and decimals
        self.pattern = re.compile(r"([A-D])\s*(-?\d*\.?\d+)")
        
        # Store latest values for the 20Hz UI update loop
        self.latest_values = {"A": "---", "B": "---", "C": "---", "D": "---"}
        
        # NEW: Deque to hold exactly 4 lines
        self.raw_lines = deque(["Waiting for connection..."] + [""]*3, maxlen=4)

        self.setup_ui()
        
        # Start the UI update timer (Fixed at 20Hz / 50ms)
        self.root.after(50, self.update_gui_from_data)

    def setup_ui(self):
        # --- Top Control Bar ---
        control_frame = ttk.Frame(self.root, padding="10")
        control_frame.pack(fill=tk.X)

        ttk.Label(control_frame, text="Port:").pack(side=tk.LEFT, padx=(0, 5))
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(control_frame, textvariable=self.port_var, width=15)
        self.port_combo.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(control_frame, text="↻", width=3, command=self.refresh_ports).pack(side=tk.LEFT, padx=(0, 15))

        self.baud_var = tk.StringVar(value="115200") 
        ttk.Combobox(control_frame, textvariable=self.baud_var, values=["9600", "115200"], width=10).pack(side=tk.LEFT, padx=(0, 15))

        self.btn_connect = ttk.Button(control_frame, text="Connect", command=self.toggle_connection)
        self.btn_connect.pack(side=tk.LEFT)

        # --- Main Display Area ---
        display_frame = ttk.Frame(self.root, padding="20")
        display_frame.pack(fill=tk.BOTH, expand=True)
        
        for i in range(2):
            display_frame.columnconfigure(i, weight=1)
            display_frame.rowconfigure(i, weight=1)

        self.val_labels = [] 
        channels = ["Front Left (A)", "Front Right (B)", "Rear Left (C)", "Rear Right (D)"]

        for i, title in enumerate(channels):
            frame = ttk.LabelFrame(display_frame, text=title, padding="10")
            frame.grid(row=i//2, column=i%2, padx=10, pady=5, sticky="nsew")
            
            lbl = ttk.Label(frame, text="---", font=("Helvetica", 24, "bold"), foreground="#007ACC")
            lbl.pack(expand=True)
            self.val_labels.append(lbl)

        # --- NEW: Corner Balance / Distribution Area ---
        stats_frame = ttk.LabelFrame(self.root, text="Corner Balance (Cross Weights)", padding="10")
        stats_frame.pack(fill=tk.X, padx=10, pady=5)
        
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.columnconfigure(1, weight=1)

        self.lbl_cross_fl_rr = ttk.Label(stats_frame, text="FL + RR: --- %", font=("Helvetica", 14, "bold"))
        self.lbl_cross_fl_rr.grid(row=0, column=0, sticky="w", pady=2)

        self.lbl_cross_fr_rl = ttk.Label(stats_frame, text="FR + RL: --- %", font=("Helvetica", 14, "bold"))
        self.lbl_cross_fr_rl.grid(row=1, column=0, sticky="w", pady=2)

        self.lbl_total_weight = ttk.Label(stats_frame, text="Total: ---", font=("Helvetica", 14))
        self.lbl_total_weight.grid(row=0, column=1, rowspan=2, sticky="e", pady=2, padx=10)

        # --- Send Commands Area ---
        command_frame = ttk.LabelFrame(self.root, text="Send Commands", padding="10")
        command_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(command_frame, text="Yes", command=lambda: self.send_serial_data("Yes")).pack(side=tk.LEFT, padx=5)
        ttk.Button(command_frame, text="No", command=lambda: self.send_serial_data("No")).pack(side=tk.LEFT, padx=5)

        ttk.Separator(command_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=15)

        self.custom_cmd_var = tk.StringVar()
        cmd_entry = ttk.Entry(command_frame, textvariable=self.custom_cmd_var, width=20)
        cmd_entry.pack(side=tk.LEFT, padx=(0, 5))
        
        cmd_entry.bind("<Return>", lambda event: self.send_custom_data())
        ttk.Button(command_frame, text="Enter Serial", command=self.send_custom_data).pack(side=tk.LEFT)

        # --- Debug Console ---
        log_frame = ttk.LabelFrame(self.root, text="Live Buffer Feed", padding="5")
        log_frame.pack(fill=tk.X, padx=10, pady=(5, 10))
        
        # NEW: Added justify=tk.LEFT so multiline output stays aligned to the left
        self.log_lbl = ttk.Label(log_frame, text="\n".join(self.raw_lines), font=("Courier", 9), justify=tk.LEFT)
        self.log_lbl.pack(anchor="w")

        self.refresh_ports()

    def send_serial_data(self, data):
        if self.ser and self.ser.is_open:
            try:
                self.ser.write(f"{data}\n".encode('utf-8'))
            except Exception as e:
                messagebox.showerror("Write Error", f"Failed to send data: {str(e)}")
        else:
            messagebox.showwarning("Not Connected", "Please connect to the serial port first.")

    def send_custom_data(self):
        data = self.custom_cmd_var.get()
        if data:
            self.send_serial_data(data)
            self.custom_cmd_var.set("") 

    def refresh_ports(self):
        ports = serial.tools.list_ports.comports()
        self.port_combo['values'] = [p.device for p in ports]
        if ports: self.port_combo.current(0)

    def toggle_connection(self):
        if self.ser is None:
            try:
                self.ser = serial.Serial(self.port_var.get(), int(self.baud_var.get()), timeout=0.1)
                self.is_reading = True
                self.btn_connect.config(text="Disconnect")
                threading.Thread(target=self.read_serial_loop, daemon=True).start()
            except Exception as e:
                messagebox.showerror("Connection Error", str(e))
        else:
            self.is_reading = False
            if self.ser: self.ser.close()
            self.ser = None
            self.btn_connect.config(text="Connect")

    def read_serial_loop(self):
        while self.is_reading and self.ser and self.ser.is_open:
            try:
                while self.ser.in_waiting > 0:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        matches = self.pattern.findall(line)
                        for char, val in matches:
                            self.latest_values[char] = val
                        
                        # NEW: Add line to rolling deque
                        self.raw_lines.append(line)
            except:
                break
            time.sleep(0.001)

    def update_gui_from_data(self):
        if hasattr(self, 'val_labels') and len(self.val_labels) == 4:
            # Update individual corner labels
            self.val_labels[0].config(text=self.latest_values["A"])
            self.val_labels[1].config(text=self.latest_values["B"])
            self.val_labels[2].config(text=self.latest_values["C"])
            self.val_labels[3].config(text=self.latest_values["D"])
            
            # NEW: Update the log label with the joined deque
            self.log_lbl.config(text="\n".join(self.raw_lines))

            # --- NEW: Math for Weight Distribution ---
            try:
                # Convert the text strings to floats for math
                # A=FL, B=FR, C=RL, D=RR
                fl = float(self.latest_values["A"])
                fr = float(self.latest_values["B"])
                rl = float(self.latest_values["C"])
                rr = float(self.latest_values["D"])

                total_weight = fl + fr + rl + rr

                # Protect against divide-by-zero if scales are exactly 0
                if total_weight > 0:
                    cross_fl_rr_pct = ((fl + rr) / total_weight) * 100
                    cross_fr_rl_pct = ((fr + rl) / total_weight) * 100

                    # Update labels formatted to 1 decimal place
                    self.lbl_cross_fl_rr.config(text=f"FL + RR: {cross_fl_rr_pct:.1f}%")
                    self.lbl_cross_fr_rl.config(text=f"FR + RL: {cross_fr_rl_pct:.1f}%")
                    self.lbl_total_weight.config(text=f"Total: {total_weight:.1f}")
                else:
                    self.lbl_cross_fl_rr.config(text="FL + RR: 0.0%")
                    self.lbl_cross_fr_rl.config(text="FR + RL: 0.0%")
                    self.lbl_total_weight.config(text="Total: 0.0")

            except ValueError:
                # If the values are still "---" or garbled letters, this catches the error
                # so the UI doesn't crash, and sets them to a safe default display.
                self.lbl_cross_fl_rr.config(text="FL + RR: --- %")
                self.lbl_cross_fr_rl.config(text="FR + RL: --- %")
                self.lbl_total_weight.config(text="Total: ---")
            
        self.root.after(50, self.update_gui_from_data)

if __name__ == "__main__":
    root = tk.Tk()
    app = SerialMonitorApp(root)
    root.mainloop()