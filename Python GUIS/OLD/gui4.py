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
        self.root.title("Corner Weight reader")
        self.root.geometry("600x550") # Slightly taller to fit the new command bar
        
        self.ser = None
        self.is_reading = False
        
        # PROPER REGEX: Captures A-D, optional spaces, optional minus, and decimals
        self.pattern = re.compile(r"([A-D])\s*(-?\d*\.?\d+)")
        
        # Store latest values for the 20Hz UI update loop
        self.latest_values = {"A": "---", "B": "---", "C": "---", "D": "---"}
        self.last_raw = "Waiting for connection..."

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

        self.baud_var = tk.StringVar(value="115200") # Default to fast baud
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
        channels = ["Front Left", "Front Right", "Rear Left", "Rear Right"]

        for i, title in enumerate(channels):
            frame = ttk.LabelFrame(display_frame, text=title, padding="10")
            frame.grid(row=i//2, column=i%2, padx=10, pady=10, sticky="nsew")
            
            lbl = ttk.Label(frame, text="---", font=("Helvetica", 24, "bold"), foreground="#007ACC")
            lbl.pack(expand=True)
            self.val_labels.append(lbl)

        # --- NEW: Send Commands Area ---
        command_frame = ttk.LabelFrame(self.root, text="Send Commands", padding="10")
        command_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(command_frame, text="Yes", command=lambda: self.send_serial_data("Y")).pack(side=tk.LEFT, padx=5)
        ttk.Button(command_frame, text="No", command=lambda: self.send_serial_data("N")).pack(side=tk.LEFT, padx=5)

        # Separator for visual cleaniness
        ttk.Separator(command_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=15)

        self.custom_cmd_var = tk.StringVar()
        cmd_entry = ttk.Entry(command_frame, textvariable=self.custom_cmd_var, width=20)
        cmd_entry.pack(side=tk.LEFT, padx=(0, 5))
        
        # Bind the 'Enter' key so you can just press Enter after typing a weight
        cmd_entry.bind("<Return>", lambda event: self.send_custom_data())
        ttk.Button(command_frame, text="Enter Weight", command=self.send_custom_data).pack(side=tk.LEFT)

        # --- Debug Console ---
        log_frame = ttk.LabelFrame(self.root, text="Live Buffer Feed", padding="5")
        log_frame.pack(fill=tk.X, padx=10, pady=5)
        self.log_lbl = ttk.Label(log_frame, text="Disconnected", font=("Courier", 9))
        self.log_lbl.pack(anchor="w")

        self.refresh_ports()

    # --- NEW: Serial Sending Methods ---
    def send_serial_data(self, data):
        if self.ser and self.ser.is_open:
            try:
                # Append a newline character so Arduino's readString/parseFloat detects the end of the input
                self.ser.write(f"{data}\n".encode('utf-8'))
            except Exception as e:
                messagebox.showerror("Write Error", f"Failed to send data: {str(e)}")
        else:
            messagebox.showwarning("Not Connected", "Please connect to the serial port first.")

    def send_custom_data(self):
        data = self.custom_cmd_var.get()
        if data:
            self.send_serial_data(data)
            self.custom_cmd_var.set("") # Clear the text box after sending

    # --- Existing Methods ---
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
        """ Drain the buffer as fast as possible in the background """
        while self.is_reading and self.ser and self.ser.is_open:
            try:
                while self.ser.in_waiting > 0:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        matches = self.pattern.findall(line)
                        for char, val in matches:
                            self.latest_values[char] = val
                        self.last_raw = line # For debug label
            except:
                break
            time.sleep(0.001)

    def update_gui_from_data(self):
        """ Update labels from the thread-safe dictionary """
        # Ensure the UI actually exists before updating
        if hasattr(self, 'val_labels') and len(self.val_labels) == 4:
            self.val_labels[0].config(text=self.latest_values["A"])
            self.val_labels[1].config(text=self.latest_values["B"])
            self.val_labels[2].config(text=self.latest_values["C"])
            self.val_labels[3].config(text=self.latest_values["D"])
            self.log_lbl.config(text=f"Raw: {self.last_raw}")
            
        self.root.after(50, self.update_gui_from_data)

if __name__ == "__main__":
    root = tk.Tk()
    app = SerialMonitorApp(root)
    root.mainloop()


    







    