#include "HX711.h"
#include <string.h>
#include <EEPROM.h>

//constant variables


// how many values are read and taken average of for readings, zeriong and calibration
int getUnits = 5;  
const  int tareUnits = 10;
const int calibrationUnits = 100;


// scale pin definitions 
const int scaleOne_Data = 7;
const int scaleOne_CLK = 6;
 
const int scaleTwo_Data = 2;
const int scaleTwo_CLK = 3;

const int scaleThree_Data = 8; 
const int scaleThree_CLK = 9;

const int scaleFour_Data = 4;
const int scaleFour_CLK = 5;
//initialise hx711's

HX711 scaleOne;
HX711 scaleTwo;
HX711 scaleThree;
HX711 scaleFour;

//Original calibration factors (DO NOT CHANGE)
float scaleOneCalibration = 21185.20;
float scaleTwoCalibration = 21004.76; 
float scaleThreeCalibration = 20439.48; 
float scaleFourCalibration = 20601.32;;  



// placeholders for EEPROM
float calcFac1 = 0;
float calcFac2 = 0;
float calcFac3 = 0;
float calcFac4 = 0;

float scaleOneOffset = 0;
float scaleTwoOffset = 0;
float scaleThreeOffset = 0;
float scaleFourOffset = 0;

//EEprom memory locations
int scaleOneTare = 0; 
int scaleTwoTare = 4;
int scaleThreeTare = 8;
int scaleFourTare = 12;

int addr1CF = 16;
int addr2CF = 20;
int addr3CF = 24;
int addr4CF = 28;


// initial definition of scale number
float numberOfScales = 1;



void setup() {
  Serial.begin(115200);


  Serial.println("How many scales used?");
  while (Serial.available() == 0){
  }
  numberOfScales = Serial.parseFloat();

  if (numberOfScales >= 1) {
    scaleOne.begin(scaleOne_Data, scaleOne_CLK);
    Serial.println("Scale initialized.");
  }
  
  if (numberOfScales >= 2) {
    scaleTwo.begin(scaleTwo_Data, scaleTwo_CLK);
    Serial.println("2 Scales initialized.");
  }
  
  if (numberOfScales >= 3) {
    scaleThree.begin(scaleThree_Data, scaleThree_CLK);
    Serial.println("3 Scales initialized.");
  }
  
  if (numberOfScales >= 4) {
    scaleFour.begin(scaleFour_Data, scaleFour_CLK);
    Serial.println("4 Scales initialized.");
  }

  while (Serial.available() > 0) {
    Serial.read(); 
  }

  delay(1000);
  Serial.println("Zero scales? Yes/No");
  while (Serial.available() == 0){
  }

  String input = Serial.readString();
  input.trim();

  while (Serial.available() > 0) {
    Serial.read(); 
  }


  if(input == "Yes"){
    zeroScales(numberOfScales);
  }
  else{
    eepromTare();
  }

  while (Serial.available() > 0) {
    Serial.read(); 
  }

  Serial.println("Calibration settings : Initial [1], Manual [2], EEPROM [3]");
  while (Serial.available() == 0){
  }
  float calibrationType = Serial.parseInt();

  if(calibrationType == 1){
    initialCalibration(numberOfScales);
  } 
  else if(calibrationType == 2){
    manualCalibration(numberOfScales);
  }
  else{
    eepromCalibrator(numberOfScales);
  }
}

void loop() {

    if(numberOfScales <=2){
    getUnits = 15;
  }



  
  if(numberOfScales >= 1){
    float scaleOne_weight = scaleOne.get_units(getUnits);
    Serial.print("A");
    Serial.print(scaleOne_weight, 2);
  }
  if(numberOfScales >= 2){
    float scaleTwo_weight = scaleTwo.get_units(getUnits);
    Serial.print("B");
    Serial.print(scaleTwo_weight, 2);
  }
  if(numberOfScales >= 3){
    float scaleThree_weight = scaleThree.get_units(getUnits);
    Serial.print("C");
    Serial.print(scaleThree_weight, 2);

  }
  if(numberOfScales >=4){
    float scaleFour_weight = scaleFour.get_units(getUnits);  
    Serial.print("D");
    Serial.print(scaleFour_weight, 2);

  }
  Serial.println(" ");
}

void initialCalibration(int nScales){
  if(nScales >=1 ){
    scaleOne.set_scale(scaleOneCalibration);
  }
  if(nScales >= 2){
  scaleTwo.set_scale(scaleTwoCalibration);
  }
  if(nScales >= 3){
  scaleThree.set_scale(scaleThreeCalibration);
  }
  if(nScales >=4){
  scaleFour.set_scale(scaleFourCalibration);
  }
}

void zeroScales(int nScales){
  //Zeroing of scales
  Serial.println("Zeroing scale, remove all weight.");
  delay(3000); 

  if(nScales >=1){
    scaleOne.tare(tareUnits);
    scaleOneOffset = scaleOne.get_offset();
    EEPROM.put(scaleOneTare,scaleOneOffset);
  }
  if(nScales >=2){
    scaleTwo.tare(tareUnits);
    scaleTwoOffset = scaleTwo.get_offset();
    EEPROM.put(scaleTwoTare, scaleTwoOffset);
  }
  if(nScales >=3){
    scaleThree.tare(tareUnits);
    scaleThreeOffset = scaleThree.get_offset();
    EEPROM.put(scaleThreeTare,scaleThreeOffset);
  }
  if(nScales >=4){
    scaleFour.tare(tareUnits);
    scaleFourOffset = scaleFour.get_offset();
    EEPROM.put(scaleFourTare, scaleFourOffset);
  }
  Serial.println("scales zeroed.");
  delay(700);

}


void manualCalibration(int nScales){
  while (Serial.available() > 0) {
    Serial.read(); 
  }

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
  float rawOne = scaleOne.get_units(calibrationUnits);
  calcFac1 = rawOne/weightKG;
  Serial.println(calcFac1);
  EEPROM.put(addr1CF, calcFac1);

  if(nScales >= 2){
  Serial.println("Place weight on scale two and press Yes to continue.");
  while(Serial.available() > 0) Serial.read(); 
  while (Serial.available() == 0){} 
  Serial.println("Calibrating...");
  float rawTwo = scaleTwo.get_units(calibrationUnits);
  calcFac2 = rawTwo/weightKG;
  Serial.println(calcFac2);
  EEPROM.put(addr2CF, calcFac2);
  }

  if(nScales >= 3){
  Serial.println("Place weight on scale three and press Yes to continue.");
  while(Serial.available() > 0) Serial.read(); 
  while (Serial.available() == 0){} 
  Serial.println("Calibrating...");
  float rawThree = scaleThree.get_units(calibrationUnits);
  calcFac3 = rawThree/weightKG;
  Serial.println(calcFac3);
  EEPROM.put(addr3CF, calcFac3);
  }

  if(nScales >= 4){
  Serial.println("Place weight on scale four and press Yes to continue.");
  while(Serial.available() > 0) Serial.read(); 
  while (Serial.available() == 0){} 
  Serial.println("Calibrating...");
  float rawFour = scaleFour.get_units(calibrationUnits);
  calcFac4 = rawFour/weightKG;
  Serial.println(calcFac4);
  EEPROM.put(addr4CF, calcFac4); 
  }
  eepromCalibrator(100);
}


void eepromTare(){
  scaleOne.set_offset(EEPROM.get(scaleOneTare, scaleOneOffset));
  scaleTwo.set_offset(EEPROM.get(scaleTwoTare, scaleTwoOffset));
  scaleThree.set_offset(EEPROM.get(scaleThreeTare, scaleThreeOffset));
  scaleFour.set_offset(EEPROM.get(scaleFourTare, scaleFourOffset));
  Serial.println("Scaled zeroed with EEPROM");
  delay(700);

}
void eepromCalibrator(int nScales){
    scaleOne.set_scale(EEPROM.get(addr1CF, calcFac1));
    scaleTwo.set_scale(EEPROM.get(addr2CF, calcFac2));
    scaleThree.set_scale(EEPROM.get(addr3CF, calcFac3));
    scaleFour.set_scale(EEPROM.get(addr4CF, calcFac4));
    Serial.println("Scales calibrated with EEPROM");
}