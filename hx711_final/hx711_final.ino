#include "HX711.h"
#include <string.h>
#include <EEPROM.h>

//constant variables


// how many values are read and taken average of for readings
const int getUnits = 5;  

// how many values are read and taken average of for zeroing
const  int tareUnits = 10;


// scale pin definitions 
const int scaleOne_Data = 2;
const int scaleOne_CLK = 3;
 
const int scaleTwo_Data = 4;
const int scaleTwo_CLK = 5;

const int scaleThree_Data = 6; 
const int scaleThree_CLK = 7;

const int scaleFour_Data = 9; 
const int scaleFour_CLK = 8;

//initialise hx711's

HX711 scaleOne;
HX711 scaleTwo;
HX711 scaleThree;
HX711 scaleFour;

//Original calibration factors (DO NOT CHANGE)
float scaleOneCalibration = 21099;
float scaleTwoCalibration = 21099; 
float scaleThreeCalibration = 21099; 
float scaleFourCalibration = 21099;  

void setup() {
  Serial.begin(115200);
  
  Serial.println("Initializing scales...");
  scaleOne.begin(scaleOne_Data, scaleOne_CLK);
  scaleTwo.begin(scaleTwo_Data, scaleTwo_CLK);
  scaleThree.begin(scaleThree_Data, scaleThree_CLK);
  scaleFour.begin(scaleFour_Data, scaleFour_CLK);
  ///////////////////////////////////////////////////


  Serial.println("Zero scales? Yes/No");
  while (Serial.available() == 0){

    }

  String input = Serial.readString();
  input.trim();

  if(input == "Y"){
    zeroScales();
  }
  
  Serial.println("Auto Calibration? Yes/No");
  while (Serial.available() == 0){
  }

  String input2 = Serial.readString();
  input2.trim();

  if(input2 == "Y"){
    initialCalibration();
  } 
  else{
    manualCalibration();
  }


  // Create GUI inputs for specific string values.

}

void loop() {
  
  float scaleOne_weight = scaleOne.get_units(getUnits);
  float scaleTwo_weight = scaleTwo.get_units(getUnits);
  float scaleThree_weight = scaleThree.get_units(getUnits);
  float scaleFour_weight = scaleFour.get_units(getUnits);

  Serial.print("A");
  Serial.print(scaleOne_weight, 2);
  
  Serial.print("B");
  Serial.print(scaleTwo_weight, 2);

  
  Serial.print("C");
  Serial.print(scaleThree_weight, 2);
 
  Serial.print("D");
  Serial.println(scaleFour_weight, 2);

}


void initialCalibration(){
  //Scale Setting
  scaleOne.set_scale(scaleOneCalibration);
  scaleTwo.set_scale(scaleTwoCalibration);
  scaleThree.set_scale(scaleThreeCalibration);
  scaleFour.set_scale(scaleFourCalibration);
  
}

void zeroScales(){
  //Zeroing of scales
  Serial.println("Zeroing scale, remove all weight.");
  delay(3000); 
  scaleOne.tare(tareUnits);
  scaleTwo.tare(tareUnits);
  scaleThree.tare(tareUnits);
  scaleFour.tare(tareUnits);
  Serial.println("scales zeroed.");

  // find out way to EEPROM zeroed scale values

}


void manualCalibration(){
  Serial.println("Enter known weight value in kilos.");
  while (Serial.available() == 0){
    }
  float weightKG = Serial.parseFloat();

  // Manual calibration of scales.

  Serial.print("Place ");
  Serial.print(weightKG);
  Serial.println(" KG on scale one and then press Yes to continue.");
  while(Serial.available() > 0) Serial.read(); 
  while (Serial.available() == 0){} 
  Serial.println("Calibrating...");
  float rawOne = scaleOne.get_units(10);


  Serial.println("Place weight on scale two and press Yes to continue.");
  while(Serial.available() > 0) Serial.read(); 
  while (Serial.available() == 0){} 
  Serial.println("Calibrating...");
  float rawTwo = scaleTwo.get_units(10);

  Serial.println("Place weight on scale three and press Yes to continue.");
  while(Serial.available() > 0) Serial.read(); 
  while (Serial.available() == 0){} 
  Serial.println("Calibrating...");
  float rawThree = scaleThree.get_units(10);

  Serial.println("Place weight on scale four and press Yes to continue.");
  while(Serial.available() > 0) Serial.read(); 
  while (Serial.available() == 0){} 
  Serial.println("Calibrating...");
  float rawFour = scaleFour.get_units(10);  

  // Write code for new calibrtaion using EEPROM and save it seperately.


  
  


}