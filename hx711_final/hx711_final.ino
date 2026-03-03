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

//Original calibration factors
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


  Serial.println("Zero scales? Y/N");
  while (Serial.available() == 0){

    }

  String input = Serial.readString();
  input.trim();

  if(input == "Y"){
    zeroScales();
  }
  
  Serial.println("Auto Calibration? Y/N");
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
}


void manualCalibration(){
  Serial.println("Enter known weight value in kilos.");
  while (Serial.available() == 0){
    }

  float weightKG = Serial.parseFloat();
  Serial.print("Place ");
  Serial.print(weightKG);
  Serial.println(" on scale one and then press any character to continue.");
  delay(3000);
  Serial.println("Calibrating...");
  int rawOne = scaleOne.get_units(10);

  Serial.println("Place weight on scale two");
  delay(4000);
  int rawTwo = scaleTwo.get_units(10);

  Serial.println("Place weight on scale three");
  delay(4000);
  int rawThree = scaleThree.get_units(10);

  Serial.println("Place weight on scale four");
  delay(4000);
  int rawFour = scaleFour.get_units(10);  

  



  Serial.println(weightKG);

}