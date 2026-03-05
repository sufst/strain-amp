import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import serial
import serial.tools.list_ports
import threading
import re
import time
import csv # NEW: Imported to handle spreadsheet formatting
from datetime import datetime 

class SerialMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Corner Weight Data Logger")
        self.root.geometry("600x650") 
        
        self.ser = None
        self.is_reading = False
        
        # --- NEW: Logging Variables ---
        self.is_logging = False
        self.recorded_data = [] # Stores the continuous stream of data
        
        self.pattern = re.compile(r"([A-D])\s*(-?\d*\.?\d+)")
        self.latest_values = {"A": "---", "B": "---", "C": "---", "D": "---"}
        self.last_raw = "Waiting for connection..."

        self.setup_ui()
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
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

        # --- Corner Balance / Distribution Area ---
        stats_frame = ttk.LabelFrame(self.root, text="Corner Balance (Cross Weights)", padding="10")
        stats_frame.pack(fill=tk.X, padx=10, pady=5)
        
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.columnconfigure(1, weight=1)
        stats_frame.columnconfigure(2, weight=1) 

        self.lbl_cross_fl_rr = ttk.Label(stats_frame, text="FL + RR: --- %", font=("Helvetica", 14, "bold"))
        self.lbl_cross_fl_rr.grid(row=0, column=0, sticky="w", pady=2)

        self.lbl_cross_fr_rl = ttk.Label(stats_frame, text="FR + RL: --- %", font=("Helvetica", 14, "bold"))
        self.lbl_cross_fr_rl.grid(row=1, column=0, sticky="w", pady=2)

        self.lbl_total_weight = ttk.Label(stats_frame, text="Total: ---", font=("Helvetica", 14))
        self.lbl_total_weight.grid(row=0, column=1, rowspan=2, sticky="e", pady=2, padx=10)

        # --- NEW: Continuous Logging Button ---
        self.btn_log = ttk.Button(stats_frame, text="▶ Start CSV Log", command=self.toggle_logging)
        self.btn_log.grid(row=0, column=2, rowspan=2, sticky="e", padx=10)

        # --- Send Commands Area ---
        command_frame = ttk.LabelFrame(self.root, text="Send Commands", padding="10")
        command_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(command_frame, text="Yes", command=lambda: self.send_serial_data("Y")).pack(side=tk.LEFT, padx=5)
        ttk.Button(command_frame, text="No", command=lambda: self.send_serial_data("N")).pack(side=tk.LEFT, padx=5)

        ttk.Separator(command_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=15)

        self.custom_cmd_var = tk.StringVar()
        cmd_entry = ttk.Entry(command_frame, textvariable=self.custom_cmd_var, width=20)
        cmd_entry.pack(side=tk.LEFT, padx=(0, 5))
        
        cmd_entry.bind("<Return>", lambda event: self.send_custom_data())
        ttk.Button(command_frame, text="Enter weight", command=self.send_custom_data).pack(side=tk.LEFT)

        # --- Debug Console ---
        log_frame = ttk.LabelFrame(self.root, text="Live Buffer Feed", padding="5")
        log_frame.pack(fill=tk.X, padx=10, pady=(5, 10))
        self.log_lbl = ttk.Label(log_frame, text="Disconnected", font=("Courier", 9))
        self.log_lbl.pack(anchor="w")

        self.refresh_ports()

    # --- NEW: Logging Controls ---
    def toggle_logging(self):
        if not self.is_logging:
            if not self.is_reading or self.latest_values["A"] == "---":
                messagebox.showwarning("No Data", "Please connect to the Arduino before starting a log.")
                return
            
            # Start Recording
            self.is_logging = True
            self.recorded_data = [] # Clear out any old logs
            self.btn_log.config(text="⏹ Stop & Save CSV")
            self.log_lbl.config(foreground="red") # Visual indicator that we are recording
        else:
            # Stop Recording & Save
            self.is_logging = False
            self.btn_log.config(text="▶ Start CSV Log")
            self.log_lbl.config(foreground="black")
            self.save_csv_file()

    def save_csv_file(self, emergency_save=False):
        if not self.recorded_data:
            return # Nothing to save

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        default_name = f"Telemetry_Log_{timestamp}.csv"

        # If it's an emergency save (app closed unexpectedly), skip the popup and force save
        if emergency_save:
            filepath = default_name
        else:
            filepath = filedialog.asksaveasfilename(
                defaultextension=".csv",
                initialfile=default_name,
                title="Save Telemetry Log",
                filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
            )
            
            if not filepath:
                return # User cancelled the save

        try:
            with open(filepath, mode='w', newline='') as file:
                writer = csv.writer(file)
                # Write the Headers
                writer.writerow(["Time", "FL (kg)", "FR (kg)", "RL (kg)", "RR (kg)", "Total (kg)", "Cross FL+RR (%)", "Cross FR+RL (%)"])
                # Write all the stored data rows
                writer.writerows(self.recorded_data)
                
            if not emergency_save:
                messagebox.showinfo("Success", f"Log saved with {len(self.recorded_data)} readings:\n{filepath}")
        except Exception as e:
            if not emergency_save:
                messagebox.showerror("Save Error", f"Could not save file.\nError: {e}")

    # --- Communication Methods ---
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
            # If we disconnect while logging, auto-stop and save
            if self.is_logging:
                self.toggle_logging()
                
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
                        self.last_raw = line 
            except:
                break
            time.sleep(0.001)

    def update_gui_from_data(self):
        if hasattr(self, 'val_labels') and len(self.val_labels) == 4:
            self.val_labels[0].config(text=self.latest_values["A"])
            self.val_labels[1].config(text=self.latest_values["B"])
            self.val_labels[2].config(text=self.latest_values["C"])
            self.val_labels[3].config(text=self.latest_values["D"])
            
            # Change debug text to show recording status
            if self.is_logging:
                self.log_lbl.config(text=f"RECORDING... ({len(self.recorded_data)} data points) | Raw: {self.last_raw}")
            else:
                self.log_lbl.config(text=f"Raw: {self.last_raw}")

            # Math block
            total_weight, cross_fl_rr_pct, cross_fr_rl_pct = 0.0, 0.0, 0.0
            
            try:
                fl = float(self.latest_values["A"])
                fr = float(self.latest_values["B"])
                rl = float(self.latest_values["C"])
                rr = float(self.latest_values["D"])
                total_weight = fl + fr + rl + rr

                if total_weight > 0:
                    cross_fl_rr_pct = ((fl + rr) / total_weight) * 100
                    cross_fr_rl_pct = ((fr + rl) / total_weight) * 100

                    self.lbl_cross_fl_rr.config(text=f"FL + RR: {cross_fl_rr_pct:.1f}%")
                    self.lbl_cross_fr_rl.config(text=f"FR + RL: {cross_fr_rl_pct:.1f}%")
                    self.lbl_total_weight.config(text=f"Total: {total_weight:.1f}")
                else:
                    self.lbl_cross_fl_rr.config(text="FL + RR: 0.0%")
                    self.lbl_cross_fr_rl.config(text="FR + RL: 0.0%")
                    self.lbl_total_weight.config(text="Total: 0.0")

            except ValueError:
                self.lbl_cross_fl_rr.config(text="FL + RR: --- %")
                self.lbl_cross_fr_rl.config(text="FR + RL: --- %")
                self.lbl_total_weight.config(text="Total: ---")

            # --- NEW: Append data to memory if logging is active ---
            if self.is_logging and self.latest_values["A"] != "---":
                current_time = datetime.now().strftime('%H:%M:%S.%f')[:-3] # Adds Millisecond precision
                self.recorded_data.append([
                    current_time,
                    self.latest_values["A"],
                    self.latest_values["B"],
                    self.latest_values["C"],
                    self.latest_values["D"],
                    f"{total_weight:.1f}",
                    f"{cross_fl_rr_pct:.1f}",
                    f"{cross_fr_rl_pct:.1f}"
                ])
            
        self.root.after(50, self.update_gui_from_data)

    def on_closing(self):
        # Emergency save if they close the app while logging
        if self.is_logging:
            self.save_csv_file(emergency_save=True)
            
        self.is_reading = False
        if self.ser and self.ser.is_open:
            self.ser.close()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = SerialMonitorApp(root)
    root.mainloop()