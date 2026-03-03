#include "HX711.h"
#include <string.h>

// 1. Define your Arduino pins here
const int LOADCELL_DOUT_PIN1 = 2;
const int LOADCELL_SCK_PIN1 = 3;
const int LOADCELL_DOUT_PIN2 = 4;
const int LOADCELL_SCK_PIN2 = 5;

HX711 scale1;
HX711 scale2;

float calibration_factor = 1; 

void setup() {
  Serial.begin(115200);
  Serial.println("Initializing the scale...");

  // Start the communication with the HX711
  scale1.begin(LOADCELL_DOUT_PIN1, LOADCELL_SCK_PIN1);
  scale2.begin(LOADCELL_DOUT_PIN2, LOADCELL_SCK_PIN2);

  Serial.println("Please remove all weight from the scale.");
  delay(3000); 

  // Reset the scale to 0 (Tare)
  scale1.tare();
  scale2.tare(2000); 
  Serial.println("Scale zeroed! Ready to weigh.");

  Serial.println("Place 25kg");
  delay(3000);
  float calibration_factor = 1;
  
  //calibration_factor = scale1.calibrate_scale(25000);
  //float calibration_factor2 = scale2.calibrate_scale(25000);
}

void loop() {
  // Apply the calibration factor
  scale1.set_scale(calibration_factor);
  scale2.set_scale(calibration_factor);

  // Read the scale (takes an average of 5 readings to smooth out noise)
  float scale1_weight = scale1.get_units(5);
  float scale2_weight = scale2.get_units(5);


  Serial.print("A");
  Serial.print(scale1_weight, 2); // Print with 2 decimal places
  Serial.print("B");
  Serial.print(scale2_weight, 2);
  
  Serial.println(" ");

  delay(12); 
}